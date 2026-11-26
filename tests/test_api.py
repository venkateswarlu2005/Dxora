import pytest
from fastapi.testclient import TestClient

from app.api.routes import get_service
from app.core.exceptions import WebsiteFetchError
from app.main import app
from app.schemas import Analysis, Brand, LinkResponse


class FakeService:
    async def analyze(self, url):
        if "unavailable" in url:
            raise WebsiteFetchError()
        return LinkResponse(
            website=url,
            brand=Brand(name="Acme", category="SaaS", summary="Demo"),
            analysis=analysis(),
        )


def analysis():
    return Analysis.model_validate(
        {
            "competitor_analysis": {
                "brand_overview": "Acme sells workflow software",
                "business_category": "SaaS",
                "competitors": [
                    {
                        "name": f"Candidate {number}",
                        "overview": "Illustrative unverified candidate.",
                    }
                    for number in range(1, 6)
                ],
            },
            "target_search_queries": [
                {
                    "query": f"workflow software {i}",
                    "platforms": ["Google"],
                    "intent": "Research",
                    "relevance": "Relevant",
                    "target_audience": "Teams",
                }
                for i in range(5)
            ],
            "seo_improvements": {
                "primary_keyword": "workflow software",
                "recommended_title": "Workflow tools",
                "title_primary_keyword": "workflow software",
                "meta_description": "Workflow software for teams",
            },
            "top_services": [],
            "target_audience": {"primary_audience": ["Teams"]},
        }
    )


@pytest.fixture
def client():
    app.dependency_overrides[get_service] = lambda: FakeService()
    with TestClient(app) as client:
        yield client
    app.dependency_overrides.clear()


def test_health(client):
    assert client.get("/health").json() == {"status": "ok"}
    assert client.get("/docs").status_code == 200


def test_valid_response_has_all_sections(client):
    response = client.post("/link-analysis", json={"url": "https://example.com"})
    assert response.status_code == 200
    body = response.json()
    assert body["success"] is True
    assert len(body["analysis"]["target_search_queries"]) == 5
    assert set(body["analysis"]) == {
        "competitor_analysis",
        "target_search_queries",
        "seo_improvements",
        "top_services",
        "target_audience",
    }


def test_invalid_url(client):
    assert client.post("/link-analysis", json={"url": "file:///etc/passwd"}).status_code == 422


def test_fetch_error_is_sanitized(client):
    response = client.post("/link-analysis", json={"url": "https://unavailable.example"})
    assert response.status_code == 422
    assert "traceback" not in response.text.lower()


def test_unexpected_error_is_sanitized():
    class BrokenService:
        async def analyze(self, url):
            raise RuntimeError("secret internal details")

    app.dependency_overrides[get_service] = lambda: BrokenService()
    try:
        with TestClient(app, raise_server_exceptions=False) as test_client:
            response = test_client.post("/link-analysis", json={"url": "https://example.com"})
        assert response.status_code == 500
        assert "secret internal details" not in response.text
    finally:
        app.dependency_overrides.clear()
