# LLM Platform Research for Website Link Analysis



## 1. Executive summary

The website-analysis API needs to turn extracted web content into five structured outputs: brand and competitor analysis, target search queries, SEO recommendations, top services, and target audience. An LLM can interpret and organize the supplied evidence, but it cannot by itself verify competitor relationships, current market facts, search rankings, or search volume. Those claims need independent sources or data.

For development with little or no API budget, **Gemini 3.8 Flash is the practical starting point** because its eligible free-tier API access can cover development within account and model quotas. Check the free-tier data-use terms before sending non-public business information.

For a paid production evaluation, compare **GPT-6 Luna** and **Claude Haiku 5.5**. At the listed standard rates and the workload assumption in this report, their estimated token cost is the same. Claude is positioned by Anthropic for high-volume, latency-sensitive tasks; OpenAI positions GPT-6 Luna for focused, high-volume tasks. These are provider descriptions, not proof of superior performance on this project. Select a production model only after a controlled task-specific evaluation.

**Groq note:** The project uses Groq's free tier with GPT-OSS 20B (`openai/gpt-oss-20b`) for development. Free access is subject to model-specific limits and availability; it is not unlimited. This note is separate from the three-model comparison below. Groq's paid Developer tier has separate token pricing.

## 2. Workload and token assumptions

Planning estimate for one complete website analysis:

| Item | Assumption |
|---|---:|
| Total input | 8,000 tokens |
| Total output | 2,000 tokens |
| Total | 10,000 tokens |

The estimate treats these as aggregate tokens across an analysis request. It assumes no retries, caching discounts, tool charges, or extra research calls. Actual token counts depend on extracted page text, prompts, JSON schema, the number of stages, tokenizer, and response length. Use provider usage metadata to replace this estimate with measured counts.

For per-million-token prices:

```text
request_cost = (input_tokens / 1,000,000 * input_price_per_1M)
             + (output_tokens / 1,000,000 * output_price_per_1M)
```

## 3. Models and pricing

Rates below are USD per one million tokens. Gemini's introductory pricing is time-limited; the table distinguishes the price through 31 December 2026 from the rate starting 1 January 2027.

| Provider and model | API access | Input / output price | Context and max output | Structured JSON |
|---|---|---:|---|---|
| OpenAI GPT-6 Luna (`gpt-6-luna`) | Paid API; model page does not list a free API tier. | $0.10 / $0.50 standard for prompts up to 272K input tokens. Long-context requests use higher rates. | 1.05M context; 128K max output. | Structured Outputs supports JSON Schema. |
| Google Gemini 3.8 Flash (`gemini-3.8-flash`) | Eligible free-tier API access, subject to quotas and terms. | Free tier; paid introductory rate $0.75 / $3.75 through 31 Dec 2026, then $1.50 / $7.50 from 1 Jan 2027. | 1M context; 64K max output. | Gemini API supports schema-constrained JSON output. |
| Anthropic Claude Haiku 5.5 (`claude-haiku-5-5`) | Paid API; no general free-token allowance is assumed here. | $0.10 / $0.50 for prompts up to 100K input tokens; $0.50 / $2.50 above 100K. | 1M context; 128K max output. | Structured outputs support JSON Schema, subject to documented schema limitations. |

OpenAI and Anthropic pricing at these model sizes is equal for the 8K/2K workload. Gemini's free tier is the lowest direct-cost option while the account remains eligible and within quota. Free-tier access is subject to account-specific availability and rate limits.

### Estimated model-token cost per analysis

| Model | Input cost | Output cost | Total |
|---|---:|---:|---:|
| GPT-6 Luna | $0.0008 | $0.0010 | **$0.0018** |
| Gemini 3.8 Flash, introductory price through 31 Dec 2026 | $0.0060 | $0.0075 | **$0.0135** |
| Gemini 3.8 Flash, price from 1 Jan 2027 | $0.0120 | $0.0150 | **$0.0270** |
| Claude Haiku 5.5, prompts up to 100K input tokens | $0.0008 | $0.0010 | **$0.0018** |

At 1,000 analyses with the same assumptions, the paid-tier estimates are $1.80 for GPT-6 Luna, $13.50 for Gemini 3.8 Flash at its introductory price ($27.00 from 1 January 2027), and $1.80 for Claude Haiku 5.5. Eligible Gemini free-tier requests may cost $0 in token fees, subject to current limits and terms.

| Analyses | GPT-6 Luna | Gemini 3.8 Flash through 31 Dec 2026 | Gemini 3.8 Flash from 1 Jan 2027 | Claude Haiku 5.5 |
|---:|---:|---:|---:|---:|
| 100 | $0.18 | $1.35 | $2.70 | $0.18 |
| 1,000 | $1.80 | $13.50 | $27.00 | $1.80 |
| 10,000 | $18.00 | $135.00 | $270.00 | $18.00 |

These figures exclude hosting, search tools, third-party search services, taxes, currency conversion, retries, prompt caching, and any pricing for long-context requests. They are planning estimates, not measured invoices.

## 4. Capability and suitability

| Criterion | GPT-6 Luna | Gemini 3.8 Flash | Claude Haiku 5.5 |
|---|---|---|---|
| Business-content understanding | Suitable candidate; task-specific accuracy must be measured. | Suitable candidate; task-specific accuracy must be measured. | Suitable candidate; task-specific accuracy must be measured. |
| Competitor analysis | Needs independent web evidence; model knowledge alone is not verification. | Needs independent web evidence; model knowledge alone is not verification. | Needs independent web evidence; model knowledge alone is not verification. |
| Structured output | JSON Schema structured outputs documented. | Native response schema supported. | JSON Schema structured outputs documented, with schema limitations. |
| Context for this workload | 8K assumed input is far below the context limit. | 8K assumed input is far below the context limit. | 8K assumed input is far below the context limit. |
| Speed evidence | OpenAI describes Luna as efficient for focused, high-volume tasks; no comparable API latency is published here. | "Flash" is Google's model-family label; no end-to-end latency for this API is established. | Anthropic describes Haiku 5.5 as the fastest Claude model; this is a vendor comparison, not a measurement of this API. |
| Accuracy evidence | No website-analysis accuracy score is published here. | No website-analysis accuracy score is published here. | No website-analysis accuracy score is published here. |

Schema-constrained generation improves output format reliability, not factual accuracy. The application should still validate the result and ground business claims in website or competitor-page evidence.

### Response speed and accuracy findings

No independently measured, comparable response-time or website-analysis accuracy results are available for these three models. This report therefore gives no numeric latency estimate and names no accuracy winner. Vendor descriptions such as "fastest" or "high-volume" are capability positioning, not a prediction of this API's total response time. The API makes sequential LLM calls and fetches websites and search results; network waits can dominate end-to-end latency.

## 5. Recommendation

1. **Development:** Use Gemini 3.8 Flash on the eligible free tier when the model is available and the account quotas and data-use terms fit the project.
2. **Free development alternative:** Groq's free tier is used by this project, subject to its current per-model rate limits. Free-tier requests do not imply unlimited throughput or a production service commitment.
3. **Paid production candidates:** Benchmark GPT-6 Luna and Claude Haiku 5.5 on the same representative websites. Their token cost is the same for the assumed workload, so decide using measured factual quality, schema reliability, latency, and failure rates.
4. **Do not claim an accuracy winner** until the models have been evaluated with identical content, prompts, schemas, and scoring criteria.

### Final recommendation summary

| Requested item | Recommendation |
|---|---|
| Recommended provider/model for development | Google Gemini API, Gemini 3.8 Flash, using eligible free-tier access. |
| Estimated input/output tokens | 8,000 input and 2,000 output per complete analysis, as a planning assumption. |
| Estimated cost | $0 within eligible free-tier quotas; otherwise about $0.0135 at the introductory paid rate through 31 Dec 2026, then about $0.027 from 1 Jan 2027. |
| Expected response time | No numeric end-to-end estimate is justified without measurement. Record p50 and p95 for full analysis and LLM-only time separately. |
| Reason | Free-tier development access, a 1M-token context window, and schema-constrained JSON output. These help cost and integration, but do not establish maximum accuracy. |
| Alternative fallback | Groq GPT-OSS 20B through Groq's free tier, subject to model-specific quotas. The app can use it as a fallback when configured. |
| Production approach | Compare GPT-6 Luna and Claude Haiku 5.5 on identical websites; select based on factual quality, JSON validity, failure rate, measured latency, and actual cost. |

## 6. Evaluation plan

Use 10-20 public websites from different sectors, such as SaaS, e-commerce, real estate, healthcare, education, finance, technology services, food, and manufacturing. Fetch each site once, preserve the extracted text, and send identical inputs, instructions, and schemas to each model.

For each run, record model ID, input and output tokens, estimated cost, end-to-end latency, JSON-schema validity, retries, and errors. Blind the model identity during human review and score:

- Business and service factual accuracy
- Competitor directness, independence, and evidence quality
- Search-query relevance
- SEO specificity
- Audience fit
- Schema validity
- Unsupported or fabricated claims, counted separately as errors

Repeat runs enough to report median and p95 latency. Separate LLM latency from website extraction and search latency. A schema-valid response is not by itself a quality score.

## 7. Cost optimization

- Remove scripts, navigation, duplicated text, and irrelevant content before prompting.
- Bound page count, extracted characters, competitor evidence, and output tokens.
- Keep competitor discovery and final analysis prompts focused on distinct tasks.
- Cache successful results briefly to avoid repeated work for the same URL.
- Limit retries and repair calls so errors do not multiply cost and latency.
- Track actual input/output usage from provider metadata; recalculate estimates when prices or model IDs change.
- For Gemini free-tier use, monitor quotas and review current data-use terms. For Groq, check the account tier and model-specific limits; paid Developer-tier usage is billed at its published rates.

## Official sources

- [OpenAI GPT-6 Luna model details and limits](https://developers.openai.com/api/docs/models/gpt-6-luna)
- [OpenAI API pricing](https://developers.openai.com/api/docs/pricing)
- [OpenAI Structured Outputs](https://developers.openai.com/api/docs/guides/structured-outputs)
- [Gemini 3.8 Flash model details](https://ai.google.dev/gemini-api/docs/latest-model)
- [Gemini API pricing and free-tier terms](https://ai.google.dev/gemini-api/docs/pricing)
- [Gemini API billing tiers and limits](https://ai.google.dev/gemini-api/docs/billing)
- [Gemini structured output](https://ai.google.dev/gemini-api/docs/structured-output)
- [Claude Haiku 5.5 model overview](https://platform.claude.com/docs/en/models/haiku-5-5/overview)
- [Anthropic model pricing](https://platform.claude.com/docs/en/about-claude/pricing)
- [Anthropic structured outputs](https://platform.claude.com/docs/en/build-with-claude/structured-outputs)
- [Groq rate limits](https://console.groq.com/docs/rate-limits)
- [Groq free and Developer tier billing details](https://console.groq.com/docs/billing-faqs)
