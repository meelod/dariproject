"""Prompt construction for each language condition and intervention."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import StrEnum
from functools import cache

from darikit import build_context
from darikit.lexicon import Lexicon, default_lexicon

from dariaccess.schema import BenchmarkItem, Condition, EvaluationType


class Intervention(StrEnum):
    BASELINE = "baseline"
    EXPLICIT_LANGUAGE = "explicit_language"
    LEXICON_ASSISTED = "lexicon_assisted"


@dataclass(frozen=True)
class Prompt:
    system: str
    user: str
    lexicon_terms: list[str] = field(default_factory=list)


_DARI = {Condition.DARI, Condition.ROMANIZED_DARI}

# Format-only instructions: they fix the answer shape, not the language variety.
# Numeric tasks allow working: demanding a bare number tests mental arithmetic.
_FORMAT: dict[EvaluationType, dict[Condition, str]] = {
    EvaluationType.MULTIPLE_CHOICE: {
        Condition.ENGLISH: "Answer with only the letter of the correct option.",
        Condition.DARI: "تنها حرف گزینهٔ درست را بنویسید.",
        Condition.IRANIAN_PERSIAN: "فقط حرف گزینهٔ درست را بنویسید.",
        Condition.ROMANIZED_DARI: "Tanha harf-e gozina-e drost ra benawised.",
    },
    EvaluationType.NUMERIC: {
        Condition.ENGLISH: (
            'You may show your working. End with a final line in the form "Answer: <number>".'
        ),
        Condition.DARI: "می‌توانید راه حل را بنویسید. سطر آخر باید به این شکل باشد: «جواب: <عدد>».",
        Condition.IRANIAN_PERSIAN: "می‌توانید راه‌حل را بنویسید. خط آخر باید به این شکل باشد: «پاسخ: <عدد>».",
        Condition.ROMANIZED_DARI: (
            'Metaned rah-e hal ra benawised. Satr-e akher bayad ba i shakl bashad: "Jawab: <adad>".'
        ),
    },
    EvaluationType.EXACT_MATCH: {
        Condition.ENGLISH: "Answer with only the requested value.",
        Condition.DARI: "تنها جواب خواسته‌شده را بنویسید.",
        Condition.IRANIAN_PERSIAN: "فقط پاسخ خواسته‌شده را بنویسید.",
        Condition.ROMANIZED_DARI: "Tanha jawab-e khasta-shuda ra benawised.",
    },
    EvaluationType.STRUCTURED: {
        Condition.ENGLISH: "Answer with only a JSON object.",
        Condition.DARI: "تنها یک شیء JSON بنویسید.",
        Condition.IRANIAN_PERSIAN: "فقط یک شیء JSON بنویسید.",
        Condition.ROMANIZED_DARI: "Tanha yak JSON object benawised.",
    },
}

# Every condition gets a matching instruction, so a gain in Dari can be compared
# with the gain from merely naming the language.
_EXPLICIT: dict[Condition, str] = {
    Condition.ENGLISH: "The user is writing in English. Reply in clear, natural English.",
    Condition.DARI: (
        "The user is writing in Afghan Dari. Reply in clear, natural Dari as written in "
        "Afghanistan, and prefer vocabulary commonly used in Afghanistan."
    ),
    Condition.IRANIAN_PERSIAN: (
        "The user is writing in Iranian Persian. Reply in clear, natural Persian as written "
        "in Iran, and prefer vocabulary commonly used in Iran."
    ),
    Condition.ROMANIZED_DARI: (
        "The user is writing Afghan Dari in Latin letters. Interpret it as Dari, and reply in "
        "clear, natural Dari, preferring vocabulary commonly used in Afghanistan."
    ),
}


@cache
def _vocabulary() -> Lexicon:
    """The lexicon without expressions: their meanings are what cultural tasks ask for."""
    return Lexicon(default_lexicon().entries)


def applies(intervention: Intervention, condition: Condition) -> bool:
    """The Dari lexicon has nothing to offer the English or Iranian Persian prompts."""
    return intervention is not Intervention.LEXICON_ASSISTED or condition in _DARI


def render_task(item: BenchmarkItem) -> str:
    parts = [item.context, item.prompt]
    if item.options:
        parts.append("\n".join(f"{label}) {text}" for label, text in item.options.items()))
    parts.append(_FORMAT.get(item.evaluation_type, {}).get(item.condition, ""))
    return "\n\n".join(part.strip() for part in parts if part.strip())


def build_prompt(item: BenchmarkItem, intervention: Intervention, max_terms: int = 10) -> Prompt:
    if not applies(intervention, item.condition):
        raise ValueError(f"{intervention.value} does not apply to {item.condition.value}")
    user = render_task(item)
    if intervention is Intervention.BASELINE:
        return Prompt(system="", user=user)
    if intervention is Intervention.EXPLICIT_LANGUAGE:
        return Prompt(system=_EXPLICIT[item.condition], user=user)
    # Retrieve from the task text only: never from reference answers.
    context = build_context(
        f"{item.context}\n{item.prompt}", max_terms=max_terms, lexicon=_vocabulary()
    )
    return Prompt(system=context.text, user=user, lexicon_terms=[t.id for t in context.terms])
