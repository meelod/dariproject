"""The provenance-tracked lexicon and expression collection."""

from __future__ import annotations

import difflib
from collections.abc import Iterable, Iterator
from dataclasses import dataclass
from enum import StrEnum
from functools import lru_cache
from importlib import resources
from pathlib import Path
from typing import Generic, Literal, Self, TypeVar

from pydantic import BaseModel, ConfigDict, Field, ValidationError, model_validator

from darikit.errors import InvalidOptionError, LexiconError
from darikit.normalize import ZWNJ, normalize
from darikit.tokenize import Token, tokenize

Domain = Literal[
    "education", "government", "health", "technology", "transport", "household",
    "food", "family", "work", "commerce", "clothing", "place", "general",
]  # fmt: skip
Variety = Literal["prs", "pes"]


class ValidationStatus(StrEnum):
    UNVERIFIED = "unverified"
    REVIEWED = "reviewed"
    DISPUTED = "disputed"
    APPROVED = "approved"
    REJECTED = "rejected"


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class Source(_Strict):
    type: Literal["project_draft", "human_authored", "published"]
    detail: str = Field(min_length=1)


class Corroboration(_Strict):
    """An independent public list containing the same lemma. Not a validation."""

    url: str
    revision: str
    listed_gloss: str
    listed_equivalent: str


class _Reviewable(_Strict):
    id: str
    language: Literal["prs"] = "prs"
    sources: tuple[Source, ...] = Field(min_length=1)
    license: str = Field(min_length=1)
    validation_status: ValidationStatus = ValidationStatus.UNVERIFIED
    reviewers: tuple[str, ...] = ()
    last_reviewed: str | None = None

    @model_validator(mode="after")
    def _reviewed_means_reviewer(self) -> Self:
        if self.validation_status is not ValidationStatus.UNVERIFIED and not self.reviewers:
            raise ValueError(f"status {self.validation_status.value!r} requires a reviewer id")
        return self


class LexiconEntry(_Reviewable):
    id: str = Field(pattern=r"^prs_\d{6}$")
    lemma: str = Field(min_length=1)
    variants: tuple[str, ...] = ()
    english_glosses: tuple[str, ...] = Field(min_length=1)
    iranian_persian_equivalents: tuple[str, ...] = ()
    romanizations: tuple[str, ...] = ()
    part_of_speech: Literal["noun", "verb", "adjective", "adverb", "phrase"]
    domain: Domain
    usage_register: str | None = None
    regional_notes: tuple[str, ...] = ()
    examples: tuple[str, ...] = ()
    notes: str | None = None
    marks_dari: bool = False
    """The lemma is evidence of Dari when seen in text of unknown variety."""
    iranian_markers: tuple[str, ...] = ()
    """Equivalents that are evidence of Iranian Persian, not merely shared words."""
    corroboration: tuple[Corroboration, ...] = ()

    @model_validator(mode="after")
    def _markers_are_equivalents(self) -> Self:
        if not set(self.iranian_markers) <= set(self.iranian_persian_equivalents):
            raise ValueError("iranian_markers must be listed in iranian_persian_equivalents")
        return self


class Expression(_Reviewable):
    id: str = Field(pattern=r"^prs_expr_\d{4}$")
    expression: str = Field(min_length=1)
    variants: tuple[str, ...] = ()
    kind: Literal["idiom", "proverb", "politeness"]
    literal_meaning: str
    intended_meaning: str
    context: str
    usage_register: str | None = None
    alternative_interpretations: tuple[str, ...] = ()
    translation_risk: str | None = None


# Endings that writers attach with a zero-width non-joiner.
_SUFFIXES = frozenset({
    "ها", "های", "هایی", "هایم", "هایت", "هایش", "هایمان", "هایتان", "هایشان", "ام", "ات",
    "اش", "ای", "اند", "ایم", "اید", "مان", "تان", "شان", "تر", "ترین",
})  # fmt: skip


@lru_cache(maxsize=16_384)  # indexes and searches key the same words repeatedly
def match_key(text: str) -> str:
    """Spelling-insensitive key: aggressive normalization, no joiners, casefolded."""
    return normalize(text, "aggressive").replace(ZWNJ, "").casefold()


def _keys(token: str) -> tuple[tuple[str, int], ...]:
    """(key, length) of a token, then of its stem when a joiner sets off an ending."""
    parts = token.split(ZWNJ)
    keys = [(match_key(token), len(token))]
    while len(parts) > 1 and match_key(parts[-1]) in _SUFFIXES:
        parts.pop()
        stem = ZWNJ.join(parts)
        keys.append((match_key(stem), len(stem)))
    return tuple(keys)


T = TypeVar("T")


@dataclass(frozen=True, slots=True)
class PhraseMatch(Generic[T]):
    value: T
    start: int
    end: int
    """End of the matched form; an ending after a joiner is left outside."""


class PhraseIndex(Generic[T]):
    """Longest-match lookup of one- or many-word forms over tokens."""

    def __init__(self, forms: Iterable[tuple[str, T]]) -> None:
        self._table: dict[tuple[str, ...], list[T]] = {}
        self._longest = 1
        for form, value in forms:
            # Writers use a space or a joiner interchangeably: سیب‌زمینی, سیب زمینی.
            for spelling in {form, form.replace(ZWNJ, " ")}:
                key = tuple(match_key(t.text) for t in tokenize(spelling))
                bucket = self._table.setdefault(key, [])
                if value not in bucket:
                    bucket.append(value)
                self._longest = max(self._longest, len(key))

    def _at(self, tokens: list[Token], start: int, size: int) -> tuple[list[T], int]:
        window = tokens[start : start + size]
        head = tuple(match_key(t.text) for t in window[:-1])
        for last, length in _keys(window[-1].text):
            if found := self._table.get((*head, last)):
                return found, window[-1].start + length
        return [], 0

    def find(self, tokens: list[Token]) -> Iterator[PhraseMatch[T]]:
        i = 0
        while i < len(tokens):
            for size in range(min(self._longest, len(tokens) - i), 0, -1):
                values, end = self._at(tokens, i, size)
                if values:
                    for value in values:
                        yield PhraseMatch(value, tokens[i].start, end)
                    i += size - 1
                    break
            i += 1


@dataclass(frozen=True, slots=True)
class LexiconMatch:
    entry: LexiconEntry
    match_type: Literal["exact", "normalized", "stem", "fuzzy"]
    matched_form: str
    similarity: float | None = None
    """String similarity for fuzzy matches. Not a probability of being right."""


class Lexicon:
    """An immutable collection of entries and expressions."""

    def __init__(
        self, entries: Iterable[LexiconEntry], expressions: Iterable[Expression] = ()
    ) -> None:
        self.entries = tuple(entries)
        self.expressions = tuple(expressions)
        self._check_unique()
        self._forms: dict[str, list[tuple[str, LexiconEntry]]] = {}
        for entry in self.entries:
            for form in (entry.lemma, *entry.variants):
                self._forms.setdefault(match_key(form), []).append((form, entry))
        self.lemma_index = PhraseIndex((f, e) for e in self.entries for f in (e.lemma, *e.variants))
        self.equivalent_index = PhraseIndex(
            (f, e) for e in self.entries for f in e.iranian_persian_equivalents
        )
        self.iranian_marker_index = PhraseIndex(
            (f, e) for e in self.entries for f in e.iranian_markers
        )
        self.expression_index = PhraseIndex(
            (f, x) for x in self.expressions for f in (x.expression, *x.variants)
        )

    def _check_unique(self) -> None:
        ids = [e.id for e in self.entries] + [x.id for x in self.expressions]
        senses = [(e.lemma, e.english_glosses) for e in self.entries]
        for label, values in (("id", ids), ("lemma and gloss", senses)):
            seen: set[object] = set()
            for value in values:
                if value in seen:
                    raise LexiconError(f"duplicate {label}: {value}")
                seen.add(value)

    @classmethod
    def from_files(cls, entries: Path, expressions: Path | None = None) -> Self:
        return cls(
            _parse(entries.read_text("utf-8"), LexiconEntry, entries.name),
            _parse(expressions.read_text("utf-8"), Expression, expressions.name)
            if expressions
            else (),
        )

    def lookup(self, word: str, *, fuzzy: bool = False, cutoff: float = 0.8) -> list[LexiconMatch]:
        if not 0 < cutoff <= 1:
            raise InvalidOptionError("cutoff must be in (0, 1]")
        word = word.strip()
        for key, length in _keys(word):
            if hits := self._forms.get(key):
                stem = length < len(word)
                return [
                    LexiconMatch(
                        e, "stem" if stem else "exact" if form == word else "normalized", form
                    )
                    for form, e in hits
                ]
        if not fuzzy:
            return []
        wanted = match_key(word)
        return [
            LexiconMatch(entry, "fuzzy", form, difflib.SequenceMatcher(None, wanted, key).ratio())
            for key in difflib.get_close_matches(wanted, self._forms, n=5, cutoff=cutoff)
            for form, entry in self._forms[key]
        ]

    def search(self, query: str) -> list[LexiconEntry]:
        """Entries whose Dari, Iranian Persian, Romanized or English text contains the query."""
        wanted = match_key(query)
        if not wanted:
            return []
        return [
            e
            for e in self.entries
            if any(
                wanted in match_key(field)
                for field in (
                    e.lemma,
                    *e.variants,
                    *e.english_glosses,
                    *e.iranian_persian_equivalents,
                    *e.romanizations,
                )
            )
        ]


M = TypeVar("M", bound=BaseModel)


def _parse(text: str, model: type[M], name: str) -> list[M]:
    records = []
    for number, line in enumerate(text.splitlines(), 1):
        if not line.strip():
            continue
        try:
            records.append(model.model_validate_json(line))
        except ValidationError as exc:
            problem = exc.errors()[0]
            where = ".".join(str(p) for p in problem["loc"]) or "record"
            raise LexiconError(f"{name}:{number}: {where}: {problem['msg']}") from exc
    return records


@lru_cache(maxsize=1)
def default_lexicon() -> Lexicon:
    """The lexicon shipped with the package."""
    data = resources.files("darikit") / "data"
    return Lexicon(
        _parse((data / "lexicon.jsonl").read_text("utf-8"), LexiconEntry, "lexicon.jsonl"),
        _parse((data / "expressions.jsonl").read_text("utf-8"), Expression, "expressions.jsonl"),
    )


def lookup(word: str, *, fuzzy: bool = False, cutoff: float = 0.8) -> list[LexiconMatch]:
    """Find a Dari word. Several matches mean several recorded senses."""
    return default_lexicon().lookup(word, fuzzy=fuzzy, cutoff=cutoff)


def search(query: str) -> list[LexiconEntry]:
    """Search every text field, including English and Iranian Persian."""
    return default_lexicon().search(query)


def _collect(word: str, field: str) -> list[str]:
    values = (v for m in lookup(word) for v in getattr(m.entry, field))
    return list(dict.fromkeys(values))


def get_equivalents(word: str) -> list[str]:
    """Iranian Persian equivalents. The Dari word may be used in Iran as well."""
    return _collect(word, "iranian_persian_equivalents")


def get_examples(word: str) -> list[str]:
    return _collect(word, "examples")


def get_variants(word: str) -> list[str]:
    return _collect(word, "variants")


def get_register(word: str) -> str | None:
    """The documented register, or None when unknown or when senses disagree."""
    found = {m.entry.usage_register for m in lookup(word)}
    return found.pop() if len(found) == 1 else None


def get_domain_terms(domain: str) -> list[LexiconEntry]:
    known = Domain.__args__  # type: ignore[attr-defined]
    if domain not in known:
        raise InvalidOptionError(f"unknown domain {domain!r}; choose from {', '.join(known)}")
    return [e for e in default_lexicon().entries if e.domain == domain]
