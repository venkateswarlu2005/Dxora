import json
import logging
import time
from collections import OrderedDict

from pydantic import BaseModel, ValidationError

from app.config import Settings
from app.core.exceptions import ProviderError
from app.prompts.analysis import SYSTEM_PROMPT, user_prompt
from app.schemas import Analysis, Brand, Competitor, LinkResponse
from app.services.competitor_service import CompetitorResearchService
from app.services.llm.providers import create_provider
from app.services.website_extractor import WebsiteExtractor

logger = logging.getLogger(__name__)


class ModelOutput(BaseModel):
    brand: Brand
    analysis: Analysis


class AnalysisService:
    def __init__(self, settings: Settings, extractor=None, provider=None):
        self.settings = settings
        self.extractor = extractor or WebsiteExtractor(settings)
        self.provider = provider
        self._cache: OrderedDict[str, tuple[float, dict]] = OrderedDict()

    async def analyze(self, url: str) -> LinkResponse:
        key = url
        cached = self._cache.get(key)
        if cached and cached[0] > time.monotonic():
            return LinkResponse.model_validate(cached[1])
        evidence = await self.extractor.fetch(url)
        provider = self.provider or create_provider(self.settings)
        competitor_service = CompetitorResearchService(self.settings, self.extractor)
        competitor_discovery_failed = False
        try:
            competitor_research = await competitor_service.research(evidence, provider)
        except Exception:
            # Competitor search is optional; a failed research pass must not block site analysis.
            logger.exception("Competitor discovery failed for %s", url)
            competitor_discovery_failed = True
            competitor_research = []
        evidence["competitor_research"] = competitor_research
        # The extracted pages also contain links, JSON-LD, and repeated paragraph data.
        # Keep only evidence the final analysis needs to reduce prompt size and avoid
        # provider token-per-minute limits while preserving page URLs for citations.
        analysis_evidence = {
            "url": evidence.get("url"),
            "title": evidence.get("title"),
            "meta_description": evidence.get("meta_description"),
            "headings": evidence.get("headings", []),
            "content": evidence.get("content", ""),
            "pages": [
                {"url": page.get("url"), "title": page.get("title")}
                for page in evidence.get("pages", [])
            ],
            "competitor_research": [
                {
                    "candidate": item.get("candidate"),
                    "rationale": item.get("rationale"),
                    "search_query": item.get("search_query"),
                    "status": item.get("status"),
                    "results": [
                        {
                            "title": result.get("title"),
                            "url": result.get("url"),
                            "snippet": (result.get("snippet") or "")[:160],
                        }
                        for result in item.get("results", [])[:2]
                    ],
                    "website_evidence": (
                        {
                            "url": item["website_evidence"].get("url"),
                            "title": item["website_evidence"].get("title"),
                            "meta_description": item["website_evidence"].get("meta_description"),
                            "content": item["website_evidence"].get("content", ""),
                        }
                        if item.get("website_evidence")
                        else None
                    ),
                }
                for item in competitor_research
            ],
        }
        competitor_sources = {
            entry["website_evidence"]["url"]: entry["candidate"]
            for entry in competitor_research
            if entry.get("website_evidence")
        }
        competitor_source_urls = set(competitor_sources)
        try:
            payload, usage = await provider.analyze(
                SYSTEM_PROMPT,
                user_prompt(
                    json.dumps(analysis_evidence, ensure_ascii=False),
                    ModelOutput.model_json_schema(),
                ),
                ModelOutput.model_json_schema(),
            )
            try:
                output = ModelOutput.model_validate(payload)
            except ValidationError as validation_error:
                repair_system = (
                    SYSTEM_PROMPT
                    + " Repair the prior response to satisfy the required schema. "
                    + "Keep factual claims grounded in the supplied website evidence."
                )
                repair_prompt = (
                    "Correct this response. Validation issues: "
                    + json.dumps(validation_error.errors(include_input=False))
                    + "\nResponse to repair:\n"
                    + json.dumps(payload, ensure_ascii=False)
                )
                payload, usage = await provider.analyze(
                    repair_system, repair_prompt, ModelOutput.model_json_schema()
                )
                output = ModelOutput.model_validate(payload)
        except Exception as exc:
            if isinstance(exc, (ValueError, TypeError)):
                raise ProviderError() from exc
            raise
        discovery_usage = competitor_service.last_usage
        usage = self._aggregate_usage(usage, discovery_usage)
        discovered_candidates = []
        seen_candidates = set()
        for entry in competitor_research:
            candidate_name = entry.get("candidate", "")
            normalized = self._normalized_name(candidate_name)
            if normalized and normalized not in seen_candidates:
                discovered_candidates.append(entry)
                seen_candidates.add(normalized)
        if len(discovered_candidates) >= 5:
            model_competitors = {
                self._normalized_name(item.name): item
                for item in output.analysis.competitor_analysis.competitors
            }
            output.analysis.competitor_analysis.competitors = [
                model_competitors.get(self._normalized_name(entry["candidate"]))
                or Competitor(
                    name=entry["candidate"],
                    overview=entry.get("rationale")
                    or "AI-generated competitor candidate; verify independently.",
                    evidence_status="unverified_candidate",
                )
                for entry in discovered_candidates[:5]
            ]
        for competitor in output.analysis.competitor_analysis.competitors:
            candidate_name = self._normalized_name(competitor.name)
            matching_urls = {
                source_url
                for source_url, discovered_name in competitor_sources.items()
                if self._normalized_name(discovered_name) == candidate_name
            }
            competitor.source_urls = [
                source_url for source_url in competitor.source_urls if source_url in matching_urls
            ]
            if competitor.evidence_status != "verified" or not matching_urls.intersection(
                competitor.source_urls
            ):
                competitor.evidence_status = "unverified_candidate"
                competitor.website = None
            else:
                competitor.website = competitor.source_urls[0]
        for service in output.analysis.top_services:
            if not service.evidence:
                service.basis = "inferred_recommendation"
        sources = list(dict.fromkeys(page["url"] for page in evidence["pages"]))
        limitations = list(output.analysis.competitor_analysis.limitations)
        if competitor_discovery_failed:
            limitations.append("Competitor discovery failed; candidates lack search verification.")
        if not competitor_source_urls:
            limitations.append(
                "No competitor pages were fetched; any candidates remain unverified."
            )
        if any(
            competitor.evidence_status == "unverified_candidate"
            for competitor in output.analysis.competitor_analysis.competitors
        ):
            limitations.append(
                "Some competitors are unverified AI candidates, not confirmed market comparisons."
            )
        limitations.extend(
            [
                "Search volumes and rankings are not queried; discovery uses DuckDuckGo results.",
                "Competitor overlap is inferred from search results and fetched page content.",
                "JavaScript-rendered content and pages outside the crawl budget may be missing.",
            ]
        )
        response = LinkResponse(
            website=url,
            brand=output.brand,
            analysis=output.analysis,
            sources=list(dict.fromkeys(sources + sorted(competitor_source_urls))),
            limitations=list(dict.fromkeys(limitations)),
            model_usage=usage,
        )
        self._cache[key] = (
            time.monotonic() + max(0, self.settings.cache_ttl_seconds),
            response.model_dump(),
        )
        while len(self._cache) > 128:
            self._cache.popitem(last=False)
        return response

    @staticmethod
    def _aggregate_usage(final_usage: dict, discovery_usage: dict) -> dict:
        combined = dict(final_usage)
        combined["llm_calls"] = 1
        if not discovery_usage:
            return combined
        for field in ("latency_ms", "input_tokens", "output_tokens"):
            first, second = final_usage.get(field), discovery_usage.get(field)
            combined[field] = (
                first + second if isinstance(first, int) and isinstance(second, int) else None
            )
        combined["llm_calls"] = 2
        return combined

    @staticmethod
    def _normalized_name(name: str) -> str:
        return "".join(character.lower() for character in name if character.isalnum())
