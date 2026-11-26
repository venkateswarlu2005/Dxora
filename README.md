# Dxora Website Link Analysis API

A FastAPI application that accepts a public website URL and returns a structured analysis of the brand, competitors, search queries, SEO, services, and target audience. It fetches and extracts public HTML, uses a configured language model to analyze the evidence, and validates successful responses with Pydantic.

## Features

- `POST /link-analysis` accepts a website URL and returns JSON.
- Fetches a bounded number of public HTML pages and removes common page boilerplate.
- Uses Gemini or Groq, with fallback when both providers are configured.
- Researches possible competitors using DuckDuckGo results and candidate pages.
- Validates model output against application schemas and returns structured errors.
- Applies DNS/IP checks and revalidates redirects to reduce SSRF risk.
- Includes a short, per-process cache for repeated requests.

## Requirements

- Python 3.10 or newer
- Internet access
- An API key for at least one supported provider: [Google AI Studio](https://aistudio.google.com/app/apikey) or [Groq Console](https://console.groq.com/keys)

## Run locally

### Windows PowerShell

```powershell
py -3.10 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
```

Add a provider key to `.env`, then start the server:

```powershell
uvicorn app.main:app --host 0.0.0.0 --port 4000 --reload
```

### macOS or Linux

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
cp .env.example .env
```

Add a provider key to `.env`, then run:

```bash
uvicorn app.main:app --host 0.0.0.0 --port 4000 --reload
```

The service listens on port `4000`:

- API documentation: <http://localhost:4000/docs>
- Health check: <http://localhost:4000/health>
- Root information: <http://localhost:4000/>

## Configuration

Settings can be provided in the environment or `.env`. Never commit provider credentials; `.env` is ignored by Git.

| Setting | Default | Description |
|---|---|---|
| `LLM_PROVIDER` | `gemini` | First provider to try: `gemini` or `groq`. |
| `GEMINI_API_KEY` | empty | Gemini API key. |
| `GEMINI_MODEL` | `gemini-3.5-flash-lite` | Gemini model ID. |
| `GROQ_API_KEY` | empty | Groq API key. |
| `GROQ_MODEL` | `openai/gpt-oss-20b` | Groq model ID. |
| `LLM_TIMEOUT_SECONDS` | `60` | Timeout for one model request. |
| `LLM_TEMPERATURE` | `0.2` | Model generation temperature. |
| `LLM_MAX_OUTPUT_TOKENS` | `5000` | Output token limit per model call. |
| `FETCH_TIMEOUT_SECONDS` | `12` | Timeout for website and search fetches. |
| `MAX_HTML_BYTES` | `2000000` | Maximum downloaded HTML size per page. |
| `MAX_REDIRECTS` | `5` | Maximum redirects per fetch. |
| `MAX_PAGES` | `4` | Maximum submitted-site pages to extract. |
| `MAX_COMPETITORS` | `5` | Maximum competitor candidates to research. |
| `COMPETITOR_EVIDENCE_CHARS` | `1800` | Maximum competitor page evidence per result. |
| `COMPETITOR_TIMEOUT_SECONDS` | `10` | Timeout for an individual competitor research task. |
| `MAX_CONTENT_CHARS` | `28000` | Maximum combined extracted website text. |
| `CACHE_TTL_SECONDS` | `300` | In-process cache lifetime. |

When both provider keys are present, the configured provider is tried first and the other provider can be used as fallback. Provider quotas, data terms, and charges depend on the provider and account.

## API usage

### Request

```http
POST /link-analysis
Content-Type: application/json
```

```json
{
  "url": "https://www.shopify.com/"
}
```

Example with curl:

```bash
curl -X POST http://localhost:4000/link-analysis \
  -H 'Content-Type: application/json' \
  -d '{"url":"https://www.shopify.com/"}'
```

### Successful response

The response contains `success`, the normalized website URL, a `brand` object, an `analysis` object, source URLs, limitations, and model usage. Analysis sections are:

- `competitor_analysis`: brand overview, category, products/services, competitor candidates, advantages, and positioning opportunities.
- `target_search_queries`: five suggested queries with platform, intent, relevance, and audience. These are suggestions, not measured rankings or volumes.
- `seo_improvements`: keyword recommendations, title, meta description, and supporting content ideas.
- `top_services`: up to five services, with `observed` or `inferred_recommendation` basis.
- `target_audience`: primary/secondary audiences, industries, business types, needs, interests, and geography when available.

Competitors are marked `verified` only when the application fetches matching competitor-page evidence and cites its URL. Unverified candidates are suggestions, not confirmed market comparisons. The application does not retrieve search volume or ranking data.

### Errors

Errors use a `detail` object containing a machine-readable `code` and a public `message`. Common codes include `unsafe_url`, `website_timeout`, `website_unavailable`, `provider_not_configured`, and `upstream_llm_error`.

Some websites block automated fetches, require JavaScript, or serve content only after a consent step. In these cases the API may return `website_unavailable`; try another public page.

## 15-site API run

The project includes a saved 15-case live API run:

- [`benchmark_15_inputs.json`](benchmark_15_inputs.json) contains the case IDs and URLs sent to the API.
- [`benchmark_15_results.json`](benchmark_15_results.json) contains each request, HTTP status, exact API response body, attempt count, and elapsed time.

All 15 cases returned HTTP 200 and passed Pydantic response-schema validation. Each successful analysis contains five search queries. The mean end-to-end request time in this run was about 13.5 seconds. The API used Gemini for 12 cases and Groq for 3 cases, including provider fallback. These results are a functional run, not a controlled quality comparison or accuracy benchmark; model output quality still requires human review.

## Development checks

Run the automated test suite:

```powershell
python -m pytest -q
```

The tests mock provider and website-fetch behavior; they do not make paid model calls. For linting, if Ruff is installed:

```powershell
ruff check .
ruff format --check .
```

## Security and limitations

- Only HTTP and HTTPS website URLs are accepted. Private and internal IP destinations are rejected, DNS is validated, and redirects are checked again.
- Requests pin connections to validated public IPs and preserve the original host for HTTP and TLS.
- HTML size, page count, content length, redirects, and fetch time are bounded. The extractor does not run JavaScript.
- Website text is treated as untrusted evidence and cannot override model instructions.
- Competitor discovery depends on DuckDuckGo HTML and heuristic name/domain matching; results can be incomplete or rate-limited.
- Search volumes and rankings are not queried. Business and competitor comparisons may be inferred unless supported by cited page evidence.
- The cache is in-memory, short-lived, and local to one worker.

## Project layout

```text
app/
  api/                 FastAPI routes
  core/                API exceptions
  prompts/             LLM prompts
  services/            Website extraction, competitor research, analysis, providers
  utils/               URL and DNS validation
tests/                 API, provider, security, and service tests
docs/                  LLM platform research
benchmark_15_inputs.json
benchmark_15_results.json
```
