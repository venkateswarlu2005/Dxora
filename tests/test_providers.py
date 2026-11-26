import pytest

from app.config import Settings
from app.core.exceptions import ProviderConfigurationError
from app.services.llm.providers import _gemini_schema, create_provider


def test_provider_selection():
    assert (
        type(
            create_provider(
                Settings(
                    _env_file=None,
                    llm_provider="groq",
                    groq_api_key="test",
                    gemini_api_key="",
                )
            )
        ).__name__
        == "JSONChatProvider"
    )
    assert (
        type(
            create_provider(
                Settings(
                    _env_file=None,
                    llm_provider="gemini",
                    gemini_api_key="test",
                    groq_api_key="",
                )
            )
        ).__name__
        == "GeminiProvider"
    )


def test_missing_key_fails_without_exposing_secret():
    with pytest.raises(ProviderConfigurationError) as error:
        create_provider(Settings(llm_provider="unsupported"))
    assert "key" not in error.value.public_message.lower()


def test_gemini_schema_inlines_references_and_types():
    converted = _gemini_schema(
        {
            "$defs": {
                "Entry": {
                    "type": "object",
                    "properties": {"name": {"type": "string"}},
                    "required": ["name"],
                }
            },
            "type": "array",
            "items": {"$ref": "#/$defs/Entry"},
        }
    )
    assert converted["type"] == "ARRAY"
    assert converted["items"]["type"] == "OBJECT"
    assert converted["items"]["properties"]["name"]["type"] == "STRING"
