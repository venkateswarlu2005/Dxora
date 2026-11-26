class LinkAnalysisError(Exception):
    status_code = 502
    code = "analysis_failed"
    public_message = "The website could not be analyzed."


class UnsafeURLError(LinkAnalysisError):
    status_code = 400
    code = "unsafe_url"
    public_message = "The URL is invalid or points to a restricted network address."


class WebsiteFetchError(LinkAnalysisError):
    status_code = 422
    code = "website_unavailable"
    public_message = "The website could not be fetched or did not provide usable HTML."


class WebsiteTimeoutError(WebsiteFetchError):
    code = "website_timeout"
    public_message = "The website request timed out."


class ProviderConfigurationError(LinkAnalysisError):
    status_code = 503
    code = "provider_not_configured"
    public_message = "The selected language model provider is not configured."


class ProviderError(LinkAnalysisError):
    status_code = 502
    code = "upstream_llm_error"
    public_message = "The language model service failed to process the analysis."
