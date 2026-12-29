"""Local HTTP backends: Ollama, and any OpenAI-compatible server.

The OpenAI-compatible adapter covers llama.cpp's ``llama-server``, ``mlx_lm.server``
and similar local servers.
"""

from __future__ import annotations

from typing import Any

import httpx

from dariaccess.providers.base import (
    GenerationRequest,
    GenerationResult,
    ModelInfo,
    ProviderError,
    as_dict,
    as_int,
)


class _HttpProvider:
    def __init__(
        self,
        model: str,
        base_url: str,
        timeout_s: float,
        *,
        headers: dict[str, str] | None = None,
        transport: httpx.BaseTransport | None = None,
    ) -> None:
        self.model = model
        self._client = httpx.Client(
            base_url=base_url.rstrip("/") + "/",
            timeout=httpx.Timeout(timeout_s, connect=10),
            headers=headers,
            transport=transport,
        )

    def _call(self, method: str, path: str, payload: dict[str, Any] | None = None) -> Any:
        try:
            response = self._client.request(method, path, json=payload)
            response.raise_for_status()
            return response.json()
        except httpx.HTTPStatusError as exc:
            code = exc.response.status_code
            raise ProviderError(
                f"HTTP {code} from {exc.request.url}: {exc.response.text[:300]}",
                retryable=code == 429 or code >= 500,
            ) from exc
        except httpx.TransportError as exc:
            raise ProviderError(
                f"cannot reach {self._client.base_url} ({type(exc).__name__}: {exc})",
                retryable=True,
            ) from exc
        except ValueError as exc:
            raise ProviderError("server returned something that is not JSON") from exc


class OllamaProvider(_HttpProvider):
    """Ollama's native chat API, which reports token counts and quantization."""

    name = "ollama"

    def __init__(
        self,
        model: str,
        base_url: str | None = None,
        timeout_s: float = 300,
        *,
        think: bool | None = None,
        num_ctx: int | None = None,
        transport: httpx.BaseTransport | None = None,
    ) -> None:
        super().__init__(
            model, base_url or "http://localhost:11434", timeout_s, transport=transport
        )
        self._think = think
        self._num_ctx = num_ctx

    def _tags(self) -> list[dict[str, Any]]:
        models = as_dict(self._call("GET", "api/tags"), "model list").get("models", [])
        return [as_dict(m, "model entry") for m in models]

    def list_models(self) -> list[str]:
        return [str(m.get("name")) for m in self._tags()]

    def describe(self) -> ModelInfo:
        entry = next((m for m in self._tags() if m.get("name") == self.model), None)
        if entry is None:
            raise ProviderError(
                f"model {self.model!r} is not installed in Ollama; "
                "run `dariaccess list-models` to see what is (nothing is downloaded for you)"
            )
        server = as_dict(self._call("GET", "api/version"), "version").get("version")
        details = entry.get("details") or {}
        return ModelInfo(
            version=entry.get("digest"),
            quantization=details.get("quantization_level"),
            backend=f"ollama {server}",
        )

    def generate(self, request: GenerationRequest) -> GenerationResult:
        options: dict[str, Any] = {
            "temperature": request.temperature,
            "top_p": request.top_p,
            "seed": request.seed,
            "num_predict": request.max_tokens,
        }
        if self._num_ctx is not None:
            options["num_ctx"] = self._num_ctx
        payload: dict[str, Any] = {
            "model": self.model,
            "messages": _messages(request),
            "stream": False,
            "options": options,
        }
        if self._think is not None:
            payload["think"] = self._think
        body = as_dict(self._call("POST", "api/chat", payload), "chat response")
        message = as_dict(body.get("message"), "chat message")
        return GenerationResult(
            text=str(message.get("content") or ""),
            input_tokens=as_int(body.get("prompt_eval_count")),
            output_tokens=as_int(body.get("eval_count")),
            finish_reason=body.get("done_reason"),
        )


class OpenAICompatibleProvider(_HttpProvider):
    name = "openai_compatible"

    def __init__(
        self,
        model: str,
        base_url: str,
        timeout_s: float = 300,
        *,
        api_key: str | None = None,
        transport: httpx.BaseTransport | None = None,
    ) -> None:
        headers = {"Authorization": f"Bearer {api_key}"} if api_key else None
        super().__init__(model, base_url, timeout_s, headers=headers, transport=transport)

    def list_models(self) -> list[str]:
        data = as_dict(self._call("GET", "models"), "model list").get("data", [])
        return [str(as_dict(m, "model entry").get("id")) for m in data]

    def describe(self) -> ModelInfo:
        # The API exposes neither a weight digest nor quantization: leave them unknown.
        return ModelInfo(backend=f"openai-compatible at {self._client.base_url}")

    def generate(self, request: GenerationRequest) -> GenerationResult:
        payload = {
            "model": self.model,
            "messages": _messages(request),
            "temperature": request.temperature,
            "top_p": request.top_p,
            "max_tokens": request.max_tokens,
            "seed": request.seed,
        }
        body = as_dict(self._call("POST", "chat/completions", payload), "chat response")
        choices = body.get("choices")
        if not choices:
            raise ProviderError("server returned no choices")
        choice = as_dict(choices[0], "choice")
        usage = body.get("usage") or {}
        return GenerationResult(
            text=str(as_dict(choice.get("message"), "chat message").get("content") or ""),
            input_tokens=as_int(usage.get("prompt_tokens")),
            output_tokens=as_int(usage.get("completion_tokens")),
            finish_reason=choice.get("finish_reason"),
        )


def _messages(request: GenerationRequest) -> list[dict[str, str]]:
    system = [{"role": "system", "content": request.system}] if request.system else []
    return [*system, {"role": "user", "content": request.user}]
