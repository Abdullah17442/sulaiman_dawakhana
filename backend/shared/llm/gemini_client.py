"""Google Gemini client with bounded requests and safe provider errors."""

import asyncio
from typing import Any

import httpx


class GeminiClientError(Exception):
    status_code = 502
    api_code = "AI_PROVIDER_ERROR"
    public_message = "The AI provider could not complete the request."

    def __init__(self) -> None:
        super().__init__(self.public_message)


class GeminiConfigurationError(GeminiClientError):
    status_code = 503
    api_code = "AI_CONFIGURATION_ERROR"
    public_message = "GEMINI_API_KEY is not configured."


class GeminiUnavailableError(GeminiClientError):
    status_code = 503
    api_code = "AI_SERVICE_UNAVAILABLE"
    public_message = "The AI service is temporarily unavailable."


class GeminiTimeoutError(GeminiClientError):
    status_code = 504
    api_code = "UPSTREAM_TIMEOUT"
    public_message = "The AI service did not respond in time."


class GeminiMalformedResponseError(GeminiClientError):
    public_message = "The AI service returned an unusable response."


class GeminiClient:
    def __init__(
        self,
        api_key: str | None,
        model: str,
        timeout_ms: int = 20_000,
        sdk_client: Any | None = None,
        provider_error_types: tuple[type[Exception], ...] = (),
    ) -> None:
        self.api_key = api_key
        self.model = model.strip()
        self.timeout_ms = timeout_ms
        self.sdk_client = sdk_client
        self.provider_error_types = provider_error_types
        if timeout_ms <= 0:
            raise GeminiConfigurationError()

    def _provider_call(
        self, prompt: str, system_instruction: str
    ) -> tuple[tuple[type[Exception], ...], Any]:
        config = {"system_instruction": system_instruction}
        if self.sdk_client is not None:
            return self.provider_error_types, lambda: self.sdk_client.models.generate_content(
                model=self.model,
                contents=prompt,
                config=config,
            )

        try:
            from google import genai
            from google.genai import errors, types
        except ImportError as exc:
            raise GeminiUnavailableError() from exc

        def generate() -> Any:
            with genai.Client(
                api_key=self.api_key,
                http_options=types.HttpOptions(timeout=self.timeout_ms),
            ) as client:
                return client.models.generate_content(
                    model=self.model,
                    contents=prompt,
                    config=config,
                )

        return (errors.APIError,), generate

    async def generate_content(
        self, prompt: str, system_instruction: str
    ) -> str:
        if not self.api_key or not self.model or self.timeout_ms <= 0:
            raise GeminiConfigurationError()

        provider_error_types, provider_call = self._provider_call(
            prompt, system_instruction
        )
        try:
            response = await asyncio.to_thread(provider_call)
        except (httpx.TimeoutException, TimeoutError) as exc:
            raise GeminiTimeoutError() from exc
        except httpx.ConnectError as exc:
            raise GeminiUnavailableError() from exc
        except provider_error_types as exc:
            code = getattr(exc, "code", None)
            if code in {408, 504}:
                raise GeminiTimeoutError() from exc
            if code in {429, 500, 502, 503}:
                raise GeminiUnavailableError() from exc
            raise GeminiClientError() from exc

        text = getattr(response, "text", None)
        if not isinstance(text, str) or not text.strip():
            raise GeminiMalformedResponseError()
        return text.strip()

# Compatibility aliases: keep legacy imports working while runtime providers use Groq.
try:
    from backend.shared.llm.groq_client import GroqConfigurationError

    GeminiConfigurationError = GroqConfigurationError
except ImportError:
    pass
