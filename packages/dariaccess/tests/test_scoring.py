import json
from typing import Any

import pytest
from dariaccess.schema import BenchmarkItem, ResponseRecord, ScoreRecord
from dariaccess.scoring import score, strip_reasoning
from hypothesis import given
from hypothesis import strategies as st

OPTIONS = {"A": "Gravity", "B": "Earth's tilt", "C": "Distance", "D": "Wind"}


def make(kind: str, reference: str, **extra: Any) -> BenchmarkItem:
    fields: dict[str, Any] = {
        "task_id": "DA_EDU_0001", "version": "0.1.0", "domain": "education", "subdomain": "x",
        "difficulty": "introductory", "original_language": "eng", "derivation": "authored",
        "language": "eng", "script": "Latn", "prompt": "q", "reference_answer": reference,
        "evaluation_type": kind, "source": "test fixture", "license": "Apache-2.0",
        "provenance": "human_authored", "synthetic": True, "validation_status": "unverified",
        "split": "pilot",
    }  # fmt: skip
    if kind == "multiple_choice":
        fields["options"] = OPTIONS
    return BenchmarkItem(**(fields | extra))


def grade(item: BenchmarkItem, text: str, **extra: Any) -> ScoreRecord:
    response = ResponseRecord(
        run_id="r", item_id=item.item_id, task_id=item.task_id, condition=item.condition,
        intervention="baseline", domain=item.domain, difficulty=item.difficulty, provider="t",
        model="t", system_prompt="", user_prompt="", parameters={}, seed=0, timestamp="t",
        response_text=text,
    )  # fmt: skip
    return score(item, response.model_copy(update=extra))


MC = make("multiple_choice", "B")


@pytest.mark.parametrize(
    "text",
    [
        "B", "b", " B. ", "(B)", "**B**", "[B]", "«B»", "B)", "\u200fB\u200f",
        "Answer: B", "The correct answer is B.", "The answer is **B**, because of the tilt.",
        "Answer:\nB", "answer is option (B)", "Correct answer: B) Earth's tilt",
        "پاسخ: B", "جواب B است", "جواب درست گزینه B است.", "پاسخ صحیح: B", "پاسخ: گزینهٔ B",
        "گزینه B", "Jawab: B", "jawab B ast", "Jawab-e sahih gozina B ast",
        "B) Earth's tilt", "B: Earth's tilt", "B Earth's tilt", "B - because the axis is tilted",
        "B is correct.", "Option B", "Earth's tilt", "Earth's tilt.", r"\boxed{B}", r"$\boxed{\text{B}}$",
        "Option A is wrong and option C is wrong. Answer: B",
        "Answer: C? No, the distance barely changes.\nFinal answer: B",
        "<think>Maybe A. Answer: A</think>\nB",
    ],
)  # fmt: skip
def test_choice_recognised(text: str) -> None:
    result = grade(MC, text)
    assert (result.status, result.parsed_answer, result.correct) == ("scored", "B", True)


@pytest.mark.parametrize(
    "text",
    [
        "", "I am not sure.", "A good question! Seasons are complicated.",
        "The answer: A warm summer follows spring.", "Answer: B or C", "Answer: B and C",
        "پاسخ: B یا C", "Answer: B. Actually, answer: C", "The answer is not B",
        "جواب B نیست", "A) Gravity\nB) Earth's tilt\nC) Distance\nD) Wind",
        "Answer: B) Wind", "Vitamin B is healthy", "Both B and C look right", "E", "Beans",
        "<think>The answer is B", "option B or option C",
    ],
)  # fmt: skip
def test_choice_not_guessed(text: str) -> None:
    result = grade(MC, text)
    assert (result.status, result.parsed_answer, result.correct) == ("unparseable", None, False)


@pytest.mark.parametrize(
    "text",
    ["A", "Answer: A", "Answer: A.", "The answer is A because of mass", "جواب A است",
     "Answer: A Gravity", "A Gravity", "A) Gravity", "A is correct"],
)  # fmt: skip
def test_article_like_label_still_accepted(text: str) -> None:
    assert grade(MC, text).parsed_answer == "A"


def test_wrong_choice_is_scored_not_unparseable() -> None:
    result = grade(MC, "Answer: D")
    assert (result.status, result.correct) == ("scored", False)


def test_numeric_options_do_not_clash_by_prefix() -> None:
    item = make("multiple_choice", "B", options={"A": "10", "B": "100"})
    assert grade(item, "B) 100").correct
    assert grade(item, "B) 10").status == "unparseable"


@pytest.mark.parametrize(
    "text",
    [
        "1250", "1,250", "۱۲۵۰", "١٢٥٠", "۱٬۲۵۰", "1250.0", "1,250 AFN", "**1250**", "$1,250$",
        "جواب: ۱۲۵۰ افغانی", "Jawab: 1250", "The answer is 1250.", "Answer: $1,250",
        "5 × 250 gives the total.\nAnswer: 1250", "Answer: 5 × 250 = 1250",
        "The answer to question 3 is unclear at first. Final answer: 1250",
        "جواب نهایی ۱۲۵۰ است", "پاسخ:\n۱۲۵۰", r"5 times 250 is \boxed{1250}",
        "Answer: 1250 AFN for 5 books", "The answer for this shop is 1250.",
    ],
)  # fmt: skip
def test_number_recognised(text: str) -> None:
    result = grade(make("numeric", "1250"), text)
    assert (result.status, result.correct) == ("scored", True), result.detail


@pytest.mark.parametrize(
    "text",
    ["", "no idea", "5 books at 250 each", "Answer: 1250 or 1300", "Answer: 5 × 250",
     "Answer: 12. Answer: 1250", "1. Multiply\n2. Get 1250", "Answer: 1250-1300", "x2", "5/0"],
)  # fmt: skip
def test_number_not_guessed(text: str) -> None:
    result = grade(make("numeric", "1250"), text)
    assert (result.status, result.correct) == ("unparseable", False)


def test_number_details() -> None:
    assert grade(make("numeric", "12.5"), "۱۲٫۵").correct
    assert grade(make("numeric", "0.75"), "3/4").correct
    assert grade(make("numeric", "-4"), "Answer: -4").correct
    assert grade(make("numeric", "-4"), "−4").correct
    assert not grade(make("numeric", "4"), "-4").correct
    assert grade(make("numeric", "3"), "Answer: 5-2 = 3").correct
    near = make("numeric", "3.14", numeric_tolerance=0.01)
    assert grade(near, "3.15").correct and not grade(near, "3.16").correct
    assert grade(make("numeric", "1", acceptable_answers=["2"]), "2").correct


@given(st.integers(-(10**9), 10**9), st.sampled_from(["0123456789", "۰۱۲۳۴۵۶۷۸۹", "٠١٢٣٤٥٦٧٨٩"]))
def test_any_integer_in_any_digit_set(value: int, digits: str) -> None:
    text = f"{value:,}".translate({ord(str(d)): c for d, c in enumerate(digits)})
    assert grade(make("numeric", str(value)), text).correct


def test_exact_match_ignores_only_orthography() -> None:
    item = make("exact_match", "کتابخانه‌ی ملی", acceptable_answers=["National Library"])
    for text in ("كتابخانه ي ملي", "«کتابخانه‌ی ملی».", "پاسخ: کتابخانه‌ی ملی", "national  library"):
        assert grade(item, text).correct, text
    wrong = grade(item, "the National Library")
    assert (wrong.status, wrong.correct) == ("scored", False)
    assert grade(item, "...").status == "unparseable"


def test_structured() -> None:
    item = make("structured", '{"name": "Laila", "fee": 200, "open": true}')
    good = '{"open": true, "fee": 200.0, "name": "laila"}'
    assert grade(item, good).correct
    assert grade(item, f"Here it is:\n```json\n{good}\n```").correct
    assert not grade(item, good.replace("true", "1")).correct
    assert not grade(item, good.replace("200.0", '"200"')).correct
    assert grade(item, f"```\n{good}\n```\n```\n{good}\n```").status == "unparseable"
    assert grade(item, "{oops").status == "unparseable"
    assert grade(make("structured", "[1, null]"), "[1, null]").correct


def test_required_facts() -> None:
    item = make(
        "required_facts", "see facts",
        required_facts=[{"id": "deadline", "any_of": ["15 Hamal", "۱۵ حمل"]},
                        {"id": "fee", "any_of": ["200"]}],
        prohibited_inferences=["free of charge"],
    )  # fmt: skip
    full = grade(item, "مهلت ۱۵ حمل است و فیس ۲۰۰ افغانی است.")
    assert (full.correct, full.fact_coverage, full.missing_facts) == (True, 1.0, [])
    half = grade(item, "The deadline is 15 Hamal; the fee is 1,200.")
    assert (half.correct, half.fact_coverage, half.missing_facts) == (False, 0.5, ["fee"])
    assert grade(item, "15 Hamal, 200.5").missing_facts == ["fee"]
    bad = grade(item, "By 15 Hamal pay 200, or it is Free of charge.")
    assert (bad.correct, bad.fact_coverage) == (False, 1.0)
    assert bad.prohibited_hits == ["free of charge"]
    empty = grade(item, "")
    assert (empty.status, empty.fact_coverage) == ("unparseable", 0.0)


def test_blank_fact_form_never_matches() -> None:
    item = make("required_facts", "x", required_facts=[{"id": "f", "any_of": [" "]}])
    assert grade(item, "anything").missing_facts == ["f"]


def test_human_rubric_error_and_truncation() -> None:
    rubric = make("human_rubric", "", rubric_id="education_v1")
    pending = grade(rubric, "text")
    assert (pending.status, pending.correct) == ("pending_human", None)
    failed = grade(MC, "B", error="timeout")
    assert (failed.status, failed.correct, failed.detail) == ("error", None, "timeout")
    assert "truncated" in grade(MC, "Answer: B", finish_reason="length").detail


def test_mismatched_item_is_refused() -> None:
    with pytest.raises(ValueError, match="scored against"):
        grade(MC, "B", item_id="DA_EDU_0002:eng_Latn")


def test_strip_reasoning() -> None:
    assert strip_reasoning("\n<think>x</think> B ") == "B"
    assert strip_reasoning("<think>never closed") == ""
    assert strip_reasoning("B <think>x</think>") == "B <think>x</think>"


@given(st.text(max_size=200))
def test_scorer_is_total(text: str) -> None:
    items = [
        MC, make("numeric", "1"), make("exact_match", "x"), make("structured", json.dumps([1])),
        make("required_facts", "x", required_facts=[{"id": "f", "any_of": ["x"]}]),
    ]  # fmt: skip
    for item in items:
        result = grade(item, text)
        assert result.correct in (True, False)
        assert result.status == "scored" or not result.correct
