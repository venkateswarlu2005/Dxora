from typing import Literal

from pydantic import BaseModel, Field, HttpUrl


class LinkRequest(BaseModel):
    url: HttpUrl


class Brand(BaseModel):
    name: str
    category: str
    summary: str


class Competitor(BaseModel):
    name: str
    website: str | None = None
    overview: str
    strengths: list[str] = []
    weaknesses_or_gaps: list[str] = []
    evidence_status: Literal["verified", "unverified_candidate"] = "unverified_candidate"
    evidence: list[str] = []
    source_urls: list[str] = []


class CompetitorAnalysis(BaseModel):
    brand_overview: str
    business_category: str
    products_services: list[str] = []
    competitors: list[Competitor] = Field(min_length=5)
    competitive_advantages: list[str] = []
    positioning_opportunities: list[str] = []
    limitations: list[str] = []


Platform = Literal["Google", "Facebook", "Instagram", "LinkedIn", "X"]


class SearchQuery(BaseModel):
    query: str
    platforms: list[Platform] = Field(min_length=1)
    intent: str
    relevance: str
    target_audience: str


class SEOImprovements(BaseModel):
    primary_keyword: str
    secondary_keywords: list[str] = []
    long_tail_keywords: list[str] = []
    business_keywords: list[str] = []
    recommended_title: str
    title_primary_keyword: str
    meta_description: str
    supporting_content: list[str] = []


class Service(BaseModel):
    name: str
    description: str
    target_industry: str
    target_customer: str
    main_benefit: str
    basis: Literal["observed", "inferred_recommendation"]
    evidence: list[str] = []


class TargetAudience(BaseModel):
    primary_audience: list[str] = []
    secondary_audience: list[str] = []
    industries: list[str] = []
    business_types: list[str] = []
    customer_profiles: list[str] = []
    geographical_focus: str | None = None
    customer_needs: list[str] = []
    interests: list[str] = []
    marketing_segments: list[str] = []


class Analysis(BaseModel):
    competitor_analysis: CompetitorAnalysis
    target_search_queries: list[SearchQuery] = Field(min_length=5, max_length=5)
    seo_improvements: SEOImprovements
    top_services: list[Service] = Field(max_length=5)
    target_audience: TargetAudience


class LinkResponse(BaseModel):
    success: bool = True
    website: str
    brand: Brand
    analysis: Analysis
    sources: list[str] = []
    limitations: list[str] = []
    model_usage: dict | None = None
