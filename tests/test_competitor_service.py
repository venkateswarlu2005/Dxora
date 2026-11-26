import asyncio

from app.config import Settings
from app.services.competitor_service import CompetitorResearchService


class SearchExtractor:
    async def _get(self, url):
        return (
            '<div class="result"><a class="result__a" href="https://www.bigcommerce.com/">'
            "BigCommerce ecommerce platform</a>"
            '<a class="result__snippet">Commerce tools for growing businesses</a></div>',
            url,
        )

    async def fetch(self, url, include_internal=True):
        assert include_internal is False
        return {
            "url": "https://www.bigcommerce.com/",
            "title": "BigCommerce",
            "meta_description": "Ecommerce software",
            "content": "BigCommerce provides ecommerce software for businesses.",
        }


class CandidateProvider:
    async def analyze(self, system, prompt, schema):
        return (
            {
                "candidates": [
                    {
                        "name": "BigCommerce",
                        "rationale": "It offers ecommerce software.",
                        "search_query": "BigCommerce ecommerce platform official website",
                    },
                    *[
                        {
                            "name": f"Alternative {number}",
                            "rationale": "Possible adjacent ecommerce platform.",
                            "search_query": f"Alternative {number} ecommerce platform",
                        }
                        for number in range(1, 5)
                    ],
                ]
            },
            {"provider": "mock", "model": "fixture", "latency_ms": 2},
        )


def test_competitor_search_and_compact_site_evidence():
    service = CompetitorResearchService(Settings(_env_file=None), SearchExtractor())
    site = {
        "url": "https://shopify.com/",
        "title": "Shopify",
        "meta_description": "Commerce software",
        "headings": ["Commerce"],
        "content": "Shopify provides ecommerce software.",
    }
    result = asyncio.run(service.research(site, CandidateProvider()))
    assert len(result) == 5
    bigcommerce = next(item for item in result if item["candidate"] == "BigCommerce")
    assert bigcommerce["status"] == "website_fetched"
    assert bigcommerce["website_evidence"]["url"] == "https://www.bigcommerce.com/"
    assert service.last_usage["provider"] == "mock"


def test_candidate_domain_matching_rejects_unrelated_domains():
    assert CompetitorResearchService._matches_candidate_domain(
        "BigCommerce", "https://www.bigcommerce.com/"
    )
    assert not CompetitorResearchService._matches_candidate_domain(
        "BigCommerce", "https://technews.example/article"
    )
