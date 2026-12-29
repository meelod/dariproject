from __future__ import annotations

import json
from collections.abc import Callable

import httpx
import pytest
from dariaccess.config import ConfigError, ModelConfig
from dariaccess.providers import (
    GenerationRequest,
    MockProvider,
    OllamaProvider,
    OpenAICompatibleProvider,
    ProviderError,
    create_provider,
)

REQUEST = GenerationRequest("x", "sys", "سلام", 0.0, 1.0, 64, 7)


def transport(handler: Callable[[httpx.Request], httpx.Response]) -> httpx.MockTransport:
    return httpx.MockTransport(handler)


def test_ollama_request_and_response():
    seen = {}

    def handler(request):
        seen["path"] = request.url.path
        seen["body"] = json.loads(request.content)
        return httpx.Response(
            200,
            json={
                "message": {"content": "جواب"},
                "prompt_eval_count": 11,
                "eval_count": 3,
                "done_reason": "stop",
            },
        )

    provider = OllamaProvider("m", think=False, num_ctx=4096, transport=transport(handler))
    result = provider.generate(REQUEST)
    assert (result.text, result.input_tokens, result.output_tokens) == ("جواب", 11, 3)
    assert seen["path"] == "/api/chat"
    assert seen["body"]["think"] is False
    assert seen["body"]["options"] == {
        "temperature": 0.0,
        "top_p": 1.0,
        "seed": 7,
        "num_predict": 64,
        "num_ctx": 4096,
    }
    assert [m["role"] for m in seen["body"]["messages"]] == ["system", "user"]


def test_ollama_describe_records_digest_and_missing_model():
    def handler(request):
        if request.url.path == "/api/version":
            return httpx.Response(200, json={"version": "9.9"})
        entry = {"name": "m", "digest": "abc", "details": {"quantization_level": "Q4_K_M"}}
        return httpx.Response(200, json={"models": [entry]})

    info = OllamaProvider("m", transport=transport(handler)).describe()
    assert (info.version, info.quantization, info.backend) == ("abc", "Q4_K_M", "ollama 9.9")
    with pytest.raises(ProviderError, match="not installed"):
        OllamaProvider("other", transport=transport(handler)).describe()


def test_openai_compatible_request_and_response():
    seen = {}

    def handler(request):
        seen["url"] = str(request.url)
        seen["auth"] = request.headers.get("authorization")
        if request.url.path.endswith("/models"):
            return httpx.Response(200, json={"data": [{"id": "m"}]})
        return httpx.Response(
            200,
            json={
                "choices": [{"message": {"content": "4"}, "finish_reason": "stop"}],
                "usage": {"prompt_tokens": 5, "completion_tokens": 1},
            },
        )

    provider = OpenAICompatibleProvider(
        "m", "http://localhost:8080/v1", api_key="k", transport=transport(handler)
    )
    assert provider.list_models() == ["m"]
    assert provider.generate(REQUEST).input_tokens == 5
    assert seen == {"url": "http://localhost:8080/v1/chat/completions", "auth": "Bearer k"}
    assert provider.describe().version is None


@pytest.mark.parametrize(
    ("response", "retryable"),
    [
        (httpx.Response(500, text="boom"), True),
        (httpx.Response(429), True),
        (httpx.Response(404, text="no model"), False),
        (httpx.Response(200, text="<html>"), False),
        (httpx.Response(200, json={"choices": []}), False),
        (httpx.Response(200, json=[]), False),
    ],
)
def test_http_failures(response, retryable):
    provider = OpenAICompatibleProvider(
        "m", "http://localhost/v1", transport=transport(lambda _: response)
    )
    with pytest.raises(ProviderError) as error:
        provider.generate(REQUEST)
    assert error.value.retryable is retryable


def test_connection_failure_is_retryable():
    def refuse(request):
        raise httpx.ConnectError("refused", request=request)

    with pytest.raises(ProviderError, match="cannot reach") as error:
        OllamaProvider("m", transport=transport(refuse)).list_models()
    assert error.value.retryable


def test_mock_is_deterministic_and_condition_blind(make_task):
    items = [i for n in range(1, 101) for i in make_task(f"DA_TST_{n:04d}")]
    provider = MockProvider(items, accuracy=0.7)

    def ask(item):
        return provider.generate(GenerationRequest(item.item_id, "", item.prompt, 0, 1, 8, 1)).text

    assert [ask(i) for i in items] == [ask(i) for i in items]
    for condition in {i.condition for i in items}:
        answers = [ask(i) for i in items if i.condition == condition]
        assert 0.5 < sum(a == "4" for a in answers) / len(answers) < 0.9


def test_mock_extremes_and_bad_accuracy(make_item):
    item = make_item()
    request = GenerationRequest(item.item_id, "", "", 0, 1, 8, 1)
    assert MockProvider([item], accuracy=1).generate(request).text == "4"
    assert MockProvider([item], accuracy=0).generate(request).text == "5.0"
    with pytest.raises(ValueError):
        MockProvider([item], accuracy=2)


def test_factory(monkeypatch, make_item):
    assert create_provider(ModelConfig(provider="mock", model="mock"), [make_item()])
    ollama = ModelConfig(provider="ollama", model="m", options={"think": False})
    assert create_provider(ollama, []).name == "ollama"
    with pytest.raises(ConfigError, match=r"model\.options"):
        create_provider(ModelConfig(provider="ollama", model="m", options={"x": 1}), [])
    with pytest.raises(ConfigError, match="base_url"):
        create_provider(ModelConfig(provider="openai_compatible", model="m"), [])
    keyed = ModelConfig(
        provider="openai_compatible", model="m", base_url="http://localhost", api_key_env="NOPE_KEY"
    )
    monkeypatch.delenv("NOPE_KEY", raising=False)
    with pytest.raises(ConfigError, match="NOPE_KEY is not set"):
        create_provider(keyed, [])
    monkeypatch.setenv("NOPE_KEY", "k")
    assert create_provider(keyed, []).name == "openai_compatible"
