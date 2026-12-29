"""Experiment configuration."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Literal, Self
from urllib.parse import urlsplit

import yaml
from pydantic import BaseModel, ConfigDict, Field, ValidationError, model_validator

from dariaccess.prompts import Intervention
from dariaccess.schema import Condition


class ConfigError(Exception):
    """The experiment configuration is missing or invalid."""


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


class ModelConfig(_Strict):
    provider: Literal["mock", "ollama", "openai_compatible"]
    model: str
    base_url: str | None = None
    api_key_env: str | None = None
    timeout_s: float = Field(default=300, gt=0)
    # Hosted endpoints cost money and receive the prompts, so they are opt-in.
    allow_external: bool = False
    options: dict[str, Any] = Field(default_factory=dict)

    @property
    def is_external(self) -> bool:
        if self.provider == "mock" or self.base_url is None:
            return False
        return urlsplit(self.base_url).hostname not in {"localhost", "127.0.0.1", "::1"}


class Pricing(_Strict):
    input_per_mtok_usd: float = Field(ge=0)
    output_per_mtok_usd: float = Field(ge=0)
    source: str = Field(min_length=1, description="Where and when the price was read")


class Sampling(_Strict):
    temperature: float = Field(default=0.0, ge=0)
    top_p: float = Field(default=1.0, gt=0, le=1)
    max_tokens: int = Field(default=512, gt=0)
    seed: int = 0


class Limits(_Strict):
    max_requests: int = Field(default=200, gt=0)
    max_cost_usd: float = Field(default=0.0, ge=0)
    max_retries: int = Field(default=2, ge=0)


class RunConfig(_Strict):
    name: str = Field(pattern=r"^[a-z0-9][a-z0-9_-]*$")
    dataset: Path
    output_dir: Path
    model: ModelConfig
    conditions: list[Condition] = Field(default_factory=lambda: list(Condition), min_length=1)
    interventions: list[Intervention] = Field(
        default_factory=lambda: [Intervention.BASELINE], min_length=1
    )
    task_ids: list[str] | None = None
    sampling: Sampling = Field(default_factory=Sampling)
    pricing: Pricing | None = None
    limits: Limits = Field(default_factory=Limits)

    @model_validator(mode="after")
    def _external_needs_consent(self) -> Self:
        if self.model.is_external:
            if not self.model.allow_external:
                raise ValueError(
                    "model.base_url is not local; set model.allow_external: true to permit "
                    "sending benchmark prompts to it"
                )
            if self.pricing is None:
                raise ValueError("external models need a pricing section so spending can be capped")
        return self


def load_config(path: Path) -> RunConfig:
    """Load YAML; relative paths are resolved against the config file."""
    if not path.is_file():
        raise ConfigError(f"config not found: {path}")
    try:
        raw = yaml.safe_load(path.read_text(encoding="utf-8"))
        config = RunConfig.model_validate(raw)
    except yaml.YAMLError as exc:
        raise ConfigError(f"{path} is not valid YAML: {exc}") from exc
    except ValidationError as exc:
        lines = [
            f"{'.'.join(str(p) for p in e['loc']) or 'config'}: {e['msg']}" for e in exc.errors()
        ]
        raise ConfigError(f"{path} is invalid:\n  " + "\n  ".join(lines)) from exc
    base = path.resolve().parent
    config.dataset = (base / config.dataset).resolve()
    config.output_dir = (base / config.output_dir).resolve()
    return config
