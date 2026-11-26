import asyncio
import json
import logging
import time

import httpx

from app.config import Settings
from app.core.exceptions import ProviderConfigurationError, ProviderError

logger = logging.getLogger(__name__)


def _log_provider_failure(provider: str, exc: Exception) -> None:
    """Log useful upstream diagnostics without logging request headers or API keys."""
    if isinstance(exc, httpx.HTTPStatusError):
        response = exc.response
        logger.error(
            "%s returned HTTP %s: %s",
            provider,
            response.status_code,
            response.text[:1000],
        )
    else:
        logger.error("%s request failed (%s): %s", provider, type(exc).__name__, str(exc))


def _gemini_schema(json_schema: dict) -> dict:
    """Inline Pydantic definitions into Gemini's typed responseSchema shape."""
    definitions = json_schema.get("$defs", {})
    type_names = {
        "object": "OBJECT",
        "array": "ARRAY",
        "string": "STRING",
        "integer": "INTEGER",
        "number": "NUMBER",
        "boolean": "BOOLEAN",
    }

    def convert(node: dict) -> dict:
        if "$ref" in node:
            definition_name = node["$ref"].rsplit("/", 1)[-1]
            return convert(definitions[definition_name])
        alternatives = node.get("anyOf")
        if alternatives:
            non_null = [item for item in alternatives if item.get("type") != "null"]
            if len(non_null) == 1:
                result = convert(non_null[0])
                result["nullable"] = True
                return result
        result = {}
        if "type" in node and node["type"] != "null":
            result["type"] = type_names.get(node["type"], node["type"].upper())
        if "description" in node:
            result["description"] = node["description"]
        if "enum" in node:
            result["enum"] = node["enum"]
        if "required" in node:
            result["required"] = node["required"]
        if "properties" in node:
            result["properties"] = {
                name: convert(value) for name, value in node["properties"].items()
            }
        if "items" in node:
            result["items"] = convert(node["items"])
        for key in ("minItems", "maxItems"):
            if key in node:
                result[key] = node[key]
        return result

    return convert(json_schema)


class JSONChatProvider:
    def __init__(self, settings: Settings, provider: str, model: str, key: str, endpoint: str):
        if not key:
            raise ProviderConfigurationError()
        self.settings, self.provider, self.model, self.key, self.endpoint = (
            settings,
            provider,
            model,
            key,
            endpoint,
        )

    async def analyze(self, system: str, prompt: str, schema: dict) -> tuple[dict, dict]:
        headers = {"Authorization": f"Bearer {self.key}", "Content-Type": "application/json"}
        body = {
            "model": self.model,
            "temperature": self.settings.llm_temperature,
            "max_tokens": self.settings.llm_max_output_tokens,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": prompt},
            ],
            "response_format": {"type": "json_object"},
        }
        last_error = None
        async with httpx.AsyncClient(
            timeout=self.settings.llm_timeout_seconds, trust_env=True
        ) as client:
            for attempt in range(3):
                started = time.perf_counter()
                try:
                    response = await client.post(self.endpoint, headers=headers, json=body)
                    if response.status_code in (429, 500, 502, 503, 504):
                        response.raise_for_status()
                    response.raise_for_status()
                    payload = response.json()
                    content = payload["choices"][0]["message"]["content"]
                    data = json.loads(content)
                    usage = payload.get("usage", {})
                    return data, {
                        "provider": self.provider,
                        "model": self.model,
                        "latency_ms": round((time.perf_counter() - started) * 1000),
                        "input_tokens": usage.get("prompt_tokens"),
                        "output_tokens": usage.get("completion_tokens"),
                    }
                except (httpx.HTTPError, ValueError, KeyError, IndexError, TypeError) as exc:
                    last_error = exc
                    if attempt < 2:
                        await asyncio.sleep(0.5 * (2**attempt))
        # One bounded repair call for syntactically/schema-invalid output.
        if isinstance(last_error, (ValueError, KeyError, IndexError, TypeError)):
            repair = (
                "Repair this response as valid JSON matching the schema. Output JSON only.\n"
                + str(content)[:10000]
            )
            try:
                retry_body = {
                    **body,
                    "messages": [
                        {"role": "system", "content": system},
                        {"role": "user", "content": prompt + "\nSchema: " + json.dumps(schema)},
                        {"role": "assistant", "content": str(content)},
                        {"role": "user", "content": repair},
                    ],
                }
                response = await client.post(self.endpoint, headers=headers, json=retry_body)
                response.raise_for_status()
                return json.loads(response.json()["choices"][0]["message"]["content"]), {
                    "provider": self.provider,
                    "model": self.model,
                    "latency_ms": None,
                }
            except Exception:
                pass
        if last_error is not None:
            _log_provider_failure(self.provider, last_error)
        raise ProviderError() from last_error


class GeminiProvider:
    def __init__(self, settings: Settings):
        if not settings.gemini_api_key:
            raise ProviderConfigurationError()
        self.settings = settings

    async def analyze(self, system: str, prompt: str, schema: dict) -> tuple[dict, dict]:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{self.settings.gemini_model}:generateContent"
        body = {
            "systemInstruction": {"parts": [{"text": system}]},
            "contents": [{"role": "user", "parts": [{"text": prompt}]}],
            "generationConfig": {
                "temperature": self.settings.llm_temperature,
                "maxOutputTokens": self.settings.llm_max_output_tokens,
                "responseMimeType": "application/json",
                "responseSchema": _gemini_schema(schema),
            },
        }
        started = time.perf_counter()
        try:
            async with httpx.AsyncClient(timeout=self.settings.llm_timeout_seconds) as client:
                response = await client.post(
                    url,
                    headers={"x-goog-api-key": self.settings.gemini_api_key},
                    json=body,
                )
            response.raise_for_status()
            payload = response.json()
            content = "".join(
                part.get("text", "") for part in payload["candidates"][0]["content"]["parts"]
            )
            usage = payload.get("usageMetadata", {})
            return json.loads(content), {
                "provider": "gemini",
                "model": self.settings.gemini_model,
                "latency_ms": round((time.perf_counter() - started) * 1000),
                "input_tokens": usage.get("promptTokenCount"),
                "output_tokens": usage.get("candidatesTokenCount"),
            }
        except Exception as exc:
            _log_provider_failure("gemini", exc)
            raise ProviderError() from exc


class FallbackProvider:
    """Try configured providers in order, moving on after an upstream failure."""

    def __init__(self, providers: list):
        self.providers = providers

    async def analyze(self, system: str, prompt: str, schema: dict) -> tuple[dict, dict]:
        last_error = None
        for index, provider in enumerate(self.providers):
            try:
                return await provider.analyze(system, prompt, schema)
            except ProviderError as exc:
                last_error = exc
                if index + 1 < len(self.providers):
                    logger.warning(
                        "LLM provider %s failed; trying configured fallback %s",
                        getattr(provider, "provider", "gemini"),
                        getattr(self.providers[index + 1], "provider", "gemini"),
                    )
        raise last_error or ProviderError()


def create_provider(settings: Settings):
    provider = settings.llm_provider.lower()
    providers = ("gemini", "groq")
    if provider not in providers:
        raise ProviderConfigurationError()

    configured = {}
    if settings.gemini_api_key:
        configured["gemini"] = GeminiProvider(settings)
    if settings.groq_api_key:
        configured["groq"] = JSONChatProvider(
            settings,
            "groq",
            settings.groq_model,
            settings.groq_api_key,
            "https://api.groq.com/openai/v1/chat/completions",
        )
    ordered = [configured[name] for name in (provider, *providers) if name in configured]
    # Remove repeats while preserving the selected provider as the first choice.
    ordered = list({id(item): item for item in ordered}.values())
    if not ordered:
        raise ProviderConfigurationError()
    return FallbackProvider(ordered) if len(ordered) > 1 else ordered[0]
