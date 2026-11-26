import asyncio

import pytest

from app.config import Settings
from app.core.exceptions import ProviderError
from app.services.analysis_service import AnalysisService


class StubExtractor:
    async def fetch(self, url):
        return {
            "url": url,
            "title": "Acme Workflows",
            "meta_description": "Automation for teams",
            "headings": ["Workflow automation"],
            "pages": [{"url": url}],
            "content": "Acme offers workflow automation to small teams.",
        }


class StubProvider:
    async def analyze(self, system, prompt, schema):
        if "Identify at least five" in system:
            return (
                {
                    "candidates": [
                        {
                            "name": f"Candidate {number}",
                            "rationale": "Candidate for further verification.",
                            "search_query": f"Candidate {number} workflow automation",
                        }
                        for number in range(1, 6)
                    ]
                },
                {"provider": "mock", "model": "fixture", "latency_ms": 1},
            )
        assert "Acme offers workflow automation" in prompt
        return (
            {
                "brand": {"name": "Acme", "category": "SaaS", "summary": "Workflow tools."},
                "analysis": {
                    "competitor_analysis": {
                        "brand_overview": "Acme provides workflow tools.",
                        "business_category": "SaaS",
                        "competitors": [
                            {
                                "name": f"Candidate {number}",
                                "overview": "A candidate for further research.",
                                "evidence_status": "verified",
                            }
                            for number in range(1, 6)
                        ],
                    },
                    "target_search_queries": [
                        {
                            "query": f"workflow automation {number}",
                            "platforms": ["Google"],
                            "intent": "Service discovery",
                            "relevance": "Based on the site description",
                            "target_audience": "Small teams",
                        }
                        for number in range(5)
                    ],
                    "seo_improvements": {
                        "primary_keyword": "workflow automation",
                        "recommended_title": "Workflow automation for teams",
                        "title_primary_keyword": "workflow automation",
                        "meta_description": "Workflow automation for small teams.",
                    },
                    "top_services": [
                        {
                            "name": "Workflow consulting",
                            "description": "Suggested configuration help.",
                            "target_industry": "Small business",
                            "target_customer": "Small teams",
                            "main_benefit": "Faster setup",
                            "basis": "observed",
                        }
                    ],
                    "target_audience": {"primary_audience": ["Small teams"]},
                },
            },
            {"provider": "mock", "model": "fixture", "latency_ms": 1},
        )


def test_mocked_full_pipeline_and_cache():
    service = AnalysisService(
        Settings(_env_file=None, cache_ttl_seconds=60),
        extractor=StubExtractor(),
        provider=StubProvider(),
    )
    first = asyncio.run(service.analyze("https://example.com/"))
    second = asyncio.run(service.analyze("https://example.com/"))
    assert first.brand.name == "Acme"
    assert len(first.analysis.target_search_queries) == 5
    assert len(first.analysis.competitor_analysis.competitors) == 5
    assert first.model_usage["provider"] == "mock"
    assert first.model_usage["llm_calls"] == 2
    assert (
        first.analysis.competitor_analysis.competitors[0].evidence_status == "unverified_candidate"
    )
    assert first.analysis.top_services[0].basis == "inferred_recommendation"
    assert second.brand.name == "Acme"


def test_invalid_model_schema_is_sanitized():
    class InvalidProvider:
        async def analyze(self, *args):
            return {"not": "the required shape"}, {}

    service = AnalysisService(
        Settings(_env_file=None), extractor=StubExtractor(), provider=InvalidProvider()
    )
    with pytest.raises(ProviderError):
        asyncio.run(service.analyze("https://example.com/"))
