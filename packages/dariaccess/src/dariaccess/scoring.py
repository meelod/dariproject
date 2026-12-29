"""Deterministic scoring of model responses.

The scorer never guesses: when no single answer can be identified, the
response is ``unparseable`` (counted as incorrect, but reported separately).
Matching is on surface forms, so it cannot see negation or paraphrase.
"""

from __future__ import annotations

import json
import re
import unicodedata
from typing import Any

from .schema import BenchmarkItem, EvaluationType, ResponseRecord, ScoreRecord

_CHAR_MAP = {ord("ي"): "ی", ord("ى"): "ی", ord("ك"): "ک", 0x0640: None, 0x200C: " "}
_CHAR_MAP |= {0x0660 + d: str(d) for d in range(10)}
_CHAR_MAP |= {0x06F0 + d: str(d) for d in range(10)}
# Bidirectional controls, zero-width marks and the BOM carry no answer content.
_CHAR_MAP |= dict.fromkeys(
    [0x200B, 0x200D, 0x200E, 0x200F, 0xFEFF, *range(0x202A, 0x202F), *range(0x2066, 0x206A)]
)
_CHAR_MAP |= {ord("−"): "-", 0x00A0: " ", 0x202F: " "}
_HARAKAT = re.compile("[\u064b-\u0652\u0670]")
_GROUPING = re.compile(r"(?<=\d)[,٬](?=\d{3}(?!\d))")


def _fold(text: str) -> str:
    """Unify digits, letters and separators while keeping case and newlines."""
    text = unicodedata.normalize("NFC", text).translate(_CHAR_MAP)
    text = re.sub("ۀ|ه\u0654", "ه", text)  # written ezafe marker, often omitted
    text = _HARAKAT.sub("", text)
    text = re.sub(r"(?<=\d)٫(?=\d)", ".", text)
    return _GROUPING.sub("", text)


def _normalize(text: str) -> str:
    return " ".join(_fold(text).casefold().split())


def strip_reasoning(text: str) -> str:
    """Drop a leading ``<think>`` block; an unclosed one leaves no answer."""
    stripped = text.lstrip()
    if stripped.startswith("<think>"):
        _, closed, rest = stripped.partition("</think>")
        return rest.strip() if closed else ""
    return text.strip()


# --- multiple choice -------------------------------------------------------

_CUE = r"(?:answer|پاسخ|جواب|\bjaw?v?aa?b|\bpas[ou]kh)"
_FINAL_CUE = r"(?:final\s+answer|(?:پاسخ|جواب)\s+نهایی|\b(?:jaw?v?aa?b|pas[ou]kh)[\s-]*(?:e|i)?\s*n[aei]haa?[iy]+)"
_LINK_WORD = (
    r"(?:is|was|should\s+be|must\s+be|the|correct|right|final|option|choice|letter|approximately|about"
    r"|صحیح|درست|نهایی|گزینه|حرف|تقریبا|sahih|sahi|durust|dorost|nihaa?yi|nahaa?yi|g[ou]?a?zina)"
)
_LINK = rf"(?:[\s:=≈\-–—(\[]+(?:{_LINK_WORD}\b)?)*"
_BECAUSE = r"(?:because|since|as|is|است|هست|چون|زیرا|ast|chun|zera|zira)\b"
_NOT = r"\s*(?:is\s+not|isn['’]t|نیست|نمی|nist|nest)"
_OR = r"(?:or|and|یا|و|ya|wa|/|,|،|&)"


def _parse_choice(text: str, options: dict[str, str]) -> tuple[str | None, str]:
    """Return (label, reason); label is None when missing or ambiguous."""
    clean = re.sub(r"[*_`#$]", "", _fold(text)).strip()
    clean = re.sub(r"\\boxed\{(?:\\text\{)?([^{}]*)\}+", r"answer: \1", clean)
    by_key = {label.casefold(): label for label in options}
    alternatives = "|".join(re.escape(k) for k in sorted(by_key, key=len, reverse=True))
    label = rf"(?P<label>{alternatives})(?!\w)"
    hedge = re.compile(rf"[)\].\s]*{_OR}\s*[(\[]?(?:{alternatives})(?!\w)", re.I)
    texts = {k: _normalize(options[v]) for k, v in by_key.items()}

    def accept(match: re.Match[str]) -> set[str]:
        """Labels asserted by a match: empty if rejected, several if hedged."""
        key = match["label"].casefold()
        rest = match.string[match.end() :]
        if re.match(_NOT, rest, re.I):
            return set()
        if hedge.match(rest):
            return {key, "another label"}
        # "A" may be the English article: demand punctuation, a line end,
        # a linking word, or the option's own text after it.
        if key == "a" and re.match(r"[ \t]+\w", rest):
            own = texts[key]
            after = _normalize(rest)
            if not re.match(_BECAUSE, rest.lstrip(), re.I) and not (own and after.startswith(own)):
                return set()
        first_line = _normalize(rest.split("\n", 1)[0]).strip(" .):-،")
        named = {k for k, v in texts.items() if v and v == first_line}
        if named and key not in named:
            return {key, *named}
        return {key}

    whole = re.fullmatch(rf"[(\[\"'«]*{label}[)\]\"'».:،]*", clean, re.I)
    if whole:
        return by_key[whole["label"].casefold()], "bare label"

    correct_word = (
        r"(?:(?:is|was)\s+(?:the\s+)?(?:correct|right)|صحیح است|درست است|sahih ast|durust ast)"
    )
    tiers = [
        (rf"{_FINAL_CUE}{_LINK}{label}", "final-answer cue"),
        (
            rf"{_CUE}{_LINK}{label}|(?<!\w){label.replace('label', 'l2')}\s+{correct_word}",
            "answer cue",
        ),
        (rf"^[ \t]*[(\[]?{label}(?:[ \t]*[)\].:،\-–]|[ \t]+(?=\S)|[ \t]*$)", "line label"),
        (rf"(?:option|choice|گزینه|g[ou]?a?zina)[\s:]+[(\[]?{label}", "option cue"),
    ]
    for pattern, reason in tiers:
        found: set[str] = set()
        for match in re.finditer(pattern, clean, re.I | re.M):
            if match["label"] is None:
                found.add(match["l2"].casefold())
            elif reason == "line label" and not _is_line_label(match, texts):
                continue
            else:
                found |= accept(match)
        if len(found) == 1:
            return by_key[found.pop()], reason
        if found:
            return None, f"ambiguous: several labels ({reason})"

    answer = _normalize(clean).strip(" .\"'«»")
    named = [k for k, v in texts.items() if v.strip(" .") == answer]
    if len(named) == 1:
        return by_key[named[0]], "option text"
    return None, "no single option label found"


def _is_line_label(match: re.Match[str], texts: dict[str, str]) -> bool:
    """A label opening a line counts if punctuated, alone, or followed by its text."""
    if not match[0].endswith((" ", "\t")):
        return True
    own = texts[match["label"].casefold()]
    return bool(own) and _normalize(match.string[match.end() :]).startswith(own)


# --- numeric ---------------------------------------------------------------

_NUMBER = re.compile(r"(?<![\w.])(?:(?<![\w)] )-)?\d+(?:\.\d+)?(?:\s*/\s*\d+(?:\.\d+)?)?(?!\d)")
_OPERATOR_OR_HEDGE = re.compile(r"\s*(?:[+\-×x*÷/^]\s*\(?\d|(?:or|to|یا|تا|ya|ta)\s+-?\d)", re.I)


def _value(token: str) -> float | None:
    numerator, slash, denominator = token.partition("/")
    if not slash:
        return float(numerator)
    return float(numerator) / float(denominator) if float(denominator) else None


def _values(text: str) -> list[float]:
    return [v for m in _NUMBER.finditer(text) if (v := _value(m[0])) is not None]


def _segment_value(segment: str) -> tuple[bool, float | None]:
    """Interpret the text after an answer cue as (number adjacent to cue, value)."""
    values = _values(segment)
    lead = re.match(rf"{_LINK}[$~]?\s*", segment, re.I)
    start = lead.end() if lead else 0
    # _LINK swallows a hyphen, so step back over a minus sign.
    if start and segment[start - 1] == "-":
        start -= 1
    number = _NUMBER.match(segment, start)
    if len(set(values)) == 1:
        return number is not None, values[0]
    if "=" in segment:
        tail = set(_values(segment.rsplit("=", 1)[1]))
        if len(tail) == 1:
            return True, tail.pop()
    if number and not _OPERATOR_OR_HEDGE.match(segment, number.end()):
        return True, _value(number[0])
    return number is not None, None


def _parse_number(text: str) -> tuple[float | None, str]:
    clean = re.sub(r"[*_`#$]", "", _fold(text))
    clean = re.sub(r"\\boxed\{([^{}]*)\}", r"answer: \1", clean)
    for cue, reason in ((_FINAL_CUE, "final-answer cue"), (_CUE, "answer cue")):
        strong: set[float | None] = set()
        loose: set[float | None] = set()
        for match in re.finditer(cue, clean, re.I):
            rest = clean[match.end() :]
            # The value may sit on the next line: "Answer:\n60".
            segment = re.split(r"\n|[.!?؟؛](?=\s|$)", rest.lstrip(" \t:\n"), maxsplit=1)[0]
            adjacent, value = _segment_value(segment)
            if adjacent:
                strong.add(value)
            elif value is not None:
                loose.add(value)
        found = strong or loose
        if len(found) == 1 and None not in found:
            return found.pop(), reason
        if found:
            return None, f"ambiguous: several numbers ({reason})"
    values = set(_values(clean))
    if len(values) == 1:
        return values.pop(), "sole number"
    return None, "several numbers without a final answer" if values else "no number found"


# --- exact, structured, facts ----------------------------------------------


def _exact(text: str) -> str:
    text = re.sub(rf"^(?:{_FINAL_CUE}|{_CUE})\s*[:=]\s*", "", _normalize(text), flags=re.I)
    return text.strip(" .!؟?،,؛;:\"'«»“”*`")


def _parse_json(text: str) -> Any:
    fences = re.findall(r"```(?:json)?\s*\n(.*?)```", text, re.S | re.I)
    if len(fences) > 1:
        raise ValueError("several fenced blocks")
    return json.loads(fences[0] if fences else text)


def _canonical(value: Any) -> Any:
    """Normalize strings and tag scalar types so that ``True`` never equals ``1``."""
    if isinstance(value, dict):
        return {_normalize(k): _canonical(v) for k, v in value.items()}
    if isinstance(value, list):
        return [_canonical(v) for v in value]
    if isinstance(value, str):
        return ("str", _normalize(value))
    if isinstance(value, bool) or value is None:
        return ("const", value)
    return ("num", float(value))


def _states(form: str, normalized_text: str) -> bool:
    """Whole-word containment; numbers do not match inside longer numbers."""
    needle = _normalize(form)
    if not needle:
        return False
    before = r"(?<!\w)" + (r"(?<!\d[.,:])" if needle[0].isdigit() else "")
    after = r"(?!\w)" + (r"(?![.,:]\d)" if needle[-1].isdigit() else "")
    return re.search(before + re.escape(needle) + after, normalized_text) is not None


# --- entry point -----------------------------------------------------------


def score(item: BenchmarkItem, response: ResponseRecord) -> ScoreRecord:
    """Score one response against its item."""
    if item.item_id != response.item_id:
        raise ValueError(f"response for {response.item_id} scored against {item.item_id}")
    record = ScoreRecord(
        run_id=response.run_id,
        item_id=item.item_id,
        task_id=item.task_id,
        condition=item.condition,
        intervention=response.intervention,
        domain=item.domain,
        difficulty=item.difficulty,
        evaluation_type=item.evaluation_type,
        status="scored",
    )
    if response.error is not None:
        record.status, record.detail = "error", response.error
        return record

    text = strip_reasoning(response.response_text)
    kind = item.evaluation_type
    if kind is EvaluationType.HUMAN_RUBRIC:
        record.status = "pending_human"
        record.detail = f"needs human scoring with rubric {item.rubric_id}"
        return record
    if kind is EvaluationType.REQUIRED_FACTS:
        normalized = _normalize(text)
        record.missing_facts = [
            f.id for f in item.required_facts if not any(_states(s, normalized) for s in f.any_of)
        ]
        record.prohibited_hits = [p for p in item.prohibited_inferences if _states(p, normalized)]
        total = len(item.required_facts)
        record.fact_coverage = (total - len(record.missing_facts)) / total
    if not text:
        record.status, record.correct, record.detail = "unparseable", False, "empty response"
        return record

    references = [item.reference_answer, *item.acceptable_answers]
    parsed: str | None = None
    if kind is EvaluationType.REQUIRED_FACTS:
        record.correct = not record.missing_facts and not record.prohibited_hits
    elif kind is EvaluationType.MULTIPLE_CHOICE:
        parsed, record.detail = _parse_choice(text, item.options)
        record.correct = parsed == item.reference_answer
    elif kind is EvaluationType.NUMERIC:
        number, record.detail = _parse_number(text)
        if number is not None:
            parsed = f"{number:g}" if abs(number) < 1e6 else repr(number)
            record.correct = any(
                abs(number - float(_fold(ref))) <= item.numeric_tolerance + 1e-9
                for ref in references
            )
    elif kind is EvaluationType.EXACT_MATCH:
        parsed = _exact(text) or None
        record.correct = parsed in {_exact(ref) for ref in references}
    else:
        try:
            answer = _parse_json(text)
        except ValueError as exc:
            record.detail = f"invalid JSON: {exc}"
        else:
            parsed = json.dumps(answer, ensure_ascii=False, sort_keys=True)
            record.correct = _canonical(answer) in [_canonical(json.loads(r)) for r in references]
    record.parsed_answer = parsed
    if parsed is None and kind is not EvaluationType.REQUIRED_FACTS:
        record.status, record.correct = "unparseable", False
    if response.finish_reason == "length":
        record.detail = f"{record.detail} (output truncated)".strip()
    return record
