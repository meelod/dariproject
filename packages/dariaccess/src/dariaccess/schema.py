"""Data contracts shared by the dataset loader, runner, scorer and reports."""

from __future__ import annotations

import json
from enum import StrEnum
from typing import Any, Literal, Self

from pydantic import BaseModel, ConfigDict, Field, model_validator


class Condition(StrEnum):
    """A language condition: ISO 639-3 code plus ISO 15924 script."""

    ENGLISH = "eng_Latn"
    DARI = "prs_Arab"
    IRANIAN_PERSIAN = "pes_Arab"
    ROMANIZED_DARI = "prs_Latn"


class EvaluationType(StrEnum):
    MULTIPLE_CHOICE = "multiple_choice"
    EXACT_MATCH = "exact_match"
    NUMERIC = "numeric"
    STRUCTURED = "structured"
    REQUIRED_FACTS = "required_facts"
    HUMAN_RUBRIC = "human_rubric"


class ValidationStatus(StrEnum):
    UNVERIFIED = "unverified"
    DRAFT = "draft"
    MACHINE_GENERATED = "machine_generated"
    PENDING_REVIEW = "pending_review"
    REVIEWED = "reviewed"
    DISPUTED = "disputed"
    ADJUDICATED = "adjudicated"
    APPROVED = "approved"
    REJECTED = "rejected"


# States that assert a human looked at the item, so reviewers must be recorded.
_HUMAN_STATES = {
    ValidationStatus.REVIEWED,
    ValidationStatus.DISPUTED,
    ValidationStatus.ADJUDICATED,
    ValidationStatus.APPROVED,
    ValidationStatus.REJECTED,
}
Domain = Literal[
    "education",
    "mathematics",
    "computer_science",
    "higher_education",
    "public_services",
    "cultural_pragmatic",
    "reading_comprehension",
    "digital_literacy",
]


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


class RequiredFact(_Strict):
    """A fact a grounded answer must state; any one surface form satisfies it."""

    id: str
    any_of: list[str] = Field(min_length=1)


class BenchmarkItem(_Strict):
    """One underlying task rendered in one language condition."""

    task_id: str = Field(pattern=r"^DA_[A-Z]{2,4}_\d{4}$")
    version: str = Field(pattern=r"^\d+\.\d+\.\d+$")
    domain: Domain
    subdomain: str
    difficulty: Literal["introductory", "intermediate", "advanced"]
    original_language: Literal["eng", "prs", "pes"]
    derivation: Literal["authored", "translated"]
    language: Literal["eng", "prs", "pes"]
    script: Literal["Arab", "Latn"]
    prompt: str = Field(min_length=1)
    context: str = ""
    options: dict[str, str] = Field(default_factory=dict)
    reference_answer: str
    acceptable_answers: list[str] = Field(default_factory=list)
    required_facts: list[RequiredFact] = Field(default_factory=list)
    prohibited_inferences: list[str] = Field(default_factory=list)
    numeric_tolerance: float = Field(default=0.0, ge=0)
    evaluation_type: EvaluationType
    rubric_id: str | None = None
    source: str = Field(min_length=1)
    license: str = Field(min_length=1)
    provenance: Literal["project_draft", "human_authored", "licensed"]
    synthetic: bool
    validation_status: ValidationStatus
    reviewers: list[str] = Field(default_factory=list)
    split: Literal["pilot", "development", "test"]
    tags: list[str] = Field(default_factory=list)

    @property
    def condition(self) -> Condition:
        return Condition(f"{self.language}_{self.script}")

    @property
    def item_id(self) -> str:
        return f"{self.task_id}:{self.condition.value}"

    @property
    def human_validated(self) -> bool:
        return self.validation_status in {ValidationStatus.APPROVED, ValidationStatus.ADJUDICATED}

    @model_validator(mode="after")
    def _check(self) -> Self:
        try:
            Condition(f"{self.language}_{self.script}")
        except ValueError as exc:
            raise ValueError(f"unsupported condition {self.language}_{self.script}") from exc
        kind = self.evaluation_type
        if kind is EvaluationType.MULTIPLE_CHOICE:
            if len(self.options) < 2:
                raise ValueError("multiple_choice needs at least two options")
            if self.reference_answer not in self.options:
                raise ValueError("reference_answer must be one of the option labels")
        elif self.options:
            raise ValueError("options are only valid for multiple_choice items")
        if kind is EvaluationType.NUMERIC:
            float(self.reference_answer)
        if kind is EvaluationType.STRUCTURED:
            json.loads(self.reference_answer)
        if kind is EvaluationType.REQUIRED_FACTS and not self.required_facts:
            raise ValueError("required_facts items need at least one required fact")
        if kind is EvaluationType.HUMAN_RUBRIC and not self.rubric_id:
            raise ValueError("human_rubric items need a rubric_id")
        if self.validation_status in _HUMAN_STATES and not self.reviewers:
            raise ValueError(f"status {self.validation_status.value!r} requires a reviewer id")
        if self.provenance == "project_draft" and not self.synthetic:
            raise ValueError("project_draft items must be marked synthetic")
        if (self.derivation == "authored") != (self.language == self.original_language):
            raise ValueError("derivation must agree with original_language")
        return self


class ResponseRecord(_Strict):
    """Everything recorded about one model call."""

    run_id: str
    item_id: str
    task_id: str
    condition: Condition
    intervention: str
    domain: str
    difficulty: str
    provider: str
    model: str
    model_version: str | None = None
    quantization: str | None = None
    backend: str | None = None
    system_prompt: str
    user_prompt: str
    parameters: dict[str, Any]
    seed: int | None
    timestamp: str
    latency_s: float | None = None
    input_tokens: int | None = None
    output_tokens: int | None = None
    cost_usd: float | None = None
    finish_reason: str | None = None
    error: str | None = None
    retry_count: int = 0
    response_text: str = ""
    prompt_chars: int = 0
    prompt_graphemes: int = 0
    prompt_bytes: int = 0


class ScoreRecord(_Strict):
    """The scorer's verdict on one response.

    ``correct`` is None unless ``status`` is ``scored`` or ``unparseable``;
    an unparseable answer counts as incorrect, but is kept distinguishable.
    """

    run_id: str
    item_id: str
    task_id: str
    condition: Condition
    intervention: str
    domain: str
    difficulty: str
    evaluation_type: EvaluationType
    status: Literal["scored", "unparseable", "pending_human", "error"]
    correct: bool | None = None
    fact_coverage: float | None = None
    missing_facts: list[str] = Field(default_factory=list)
    prohibited_hits: list[str] = Field(default_factory=list)
    parsed_answer: str | None = None
    detail: str = ""
