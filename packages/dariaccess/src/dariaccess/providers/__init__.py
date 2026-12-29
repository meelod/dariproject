"""Model backends and the factory that builds one from a config."""

from __future__ import annotations

import os
from collections.abc import Sequence

from dariaccess.config import ConfigError, ModelConfig
from dariaccess.providers.base import (
    GenerationRequest,
    GenerationResult,
    ModelInfo,
    Provider,
    ProviderError,
)
from dariaccess.providers.http import OllamaProvider, OpenAICompatibleProvider
from dariaccess.providers.mock import MockProvider
from dariaccess.schema import BenchmarkItem

__all__ = [
    "GenerationRequest",
    "GenerationResult",
    "MockProvider",
    "ModelInfo",
    "OllamaProvider",
    "OpenAICompatibleProvider",
    "Provider",
    "ProviderError",
    "create_provider",
]


def create_provider(config: ModelConfig, items: Sequence[BenchmarkItem]) -> Provider:
    try:
        if config.provider == "mock":
            return MockProvider(items, **config.options)
        if config.provider == "ollama":
            return OllamaProvider(config.model, config.base_url, config.timeout_s, **config.options)
        if config.base_url is None:
            raise ConfigError("openai_compatible needs model.base_url")
        api_key = None
        if config.api_key_env:
            api_key = os.environ.get(config.api_key_env)
            if not api_key:
                raise ConfigError(f"environment variable {config.api_key_env} is not set")
        return OpenAICompatibleProvider(
            config.model, config.base_url, config.timeout_s, api_key=api_key, **config.options
        )
    except TypeError as exc:
        raise ConfigError(f"unknown model.options for {config.provider}: {exc}") from exc
