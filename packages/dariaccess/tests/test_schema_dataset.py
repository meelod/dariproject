from __future__ import annotations

import io
from contextlib import redirect_stdout
from pathlib import Path

import pytest
from dariaccess import dataset
from dariaccess.schema import Condition, EvaluationType
from pydantic import ValidationError


def write(path: Path, items) -> Path:
    path.write_text("".join(i.model_dump_json() + "\n" for i in items), encoding="utf-8")
    return path


@pytest.mark.parametrize(
    ("overrides", "message"),
    [
        ({"evaluation_type": "multiple_choice"}, "at least two options"),
        (
            {"evaluation_type": "multiple_choice", "options": {"A": "x", "B": "y"}},
            "one of the option labels",
        ),
        ({"options": {"A": "x", "B": "y"}}, "only valid for multiple_choice"),
        ({"reference_answer": "four"}, "could not convert"),
        ({"evaluation_type": "structured", "reference_answer": "{"}, "structured|Expecting"),
        ({"evaluation_type": "required_facts"}, "at least one required fact"),
        ({"evaluation_type": "human_rubric"}, "rubric_id"),
        ({"validation_status": "approved"}, "requires a reviewer"),
        ({"provenance": "project_draft"}, "marked synthetic"),
        ({"derivation": "translated"}, "derivation must agree"),
        ({"language": "eng", "script": "Arab"}, "unsupported condition"),
        ({"surprise": 1}, "Extra inputs"),
    ],
)
def test_schema_rejects(make_item, overrides, message):
    with pytest.raises(ValidationError, match=message):
        make_item(**overrides)


def test_item_identity(make_item):
    item = make_item(language="prs", script="Latn")
    assert item.condition is Condition.ROMANIZED_DARI
    assert item.item_id == "DA_TST_0001:prs_Latn"
    assert not item.human_validated
    assert make_item(validation_status="approved", reviewers=["r1"]).human_validated


def messages(items) -> list[str]:
    return [i.message for i in dataset.check_items(items) if i.level == "error"]


def test_complete_task_has_no_errors(make_task):
    assert messages(make_task()) == []


def test_missing_and_duplicate_conditions(make_task):
    task = make_task()
    assert messages(task[1:]) == ["condition eng_Latn is missing"]
    assert messages([*task, task[0]]) == ["condition eng_Latn is duplicated (2 times)"]


def test_conditions_must_agree(make_task):
    task = make_task()
    task[0] = task[0].model_copy(update={"split": "test", "reference_answer": "5"})
    found = messages(task)
    assert "split differs between conditions" in found
    assert "reference_answer differs between conditions" in found


def test_same_text_in_two_splits_is_leakage(make_task):
    first = make_task("DA_TST_0001", prompt="Same  TEXT")
    second = make_task("DA_TST_0002", prompt="same text", split="test")
    assert "identical text used by several tasks" in messages([*first, *second])


def test_reference_must_pass_its_own_scoring(make_item):
    # Regression: the key accepted "photo" while the reference said "photograph".
    item = make_item(
        evaluation_type="required_facts",
        reference_answer="One photograph.",
        required_facts=[{"id": "photo", "any_of": ["photo"]}],
    )
    assert "reference_answer does not pass its own scoring (missing: photo)" in messages([item])


def test_load_reports_every_bad_line(tmp_path, make_item):
    good = make_item().model_dump_json()
    path = tmp_path / "d.jsonl"
    path.write_text(f'{good}\n\n{{"task_id": 1}}\nnot json\n', encoding="utf-8")
    with pytest.raises(dataset.DatasetError) as error:
        dataset.load_items(path)
    assert "line 3: task_id" in str(error.value)
    assert "line 4" in str(error.value)


def test_load_missing_and_empty(tmp_path):
    with pytest.raises(dataset.DatasetError, match="not found"):
        dataset.load_items(tmp_path / "none.jsonl")
    (tmp_path / "e.jsonl").write_text("\n")
    with pytest.raises(dataset.DatasetError, match="no items"):
        dataset.load_items(tmp_path / "e.jsonl")


def test_checksum_detects_edits(tmp_path, make_item):
    path = write(tmp_path / "d.jsonl", [make_item()])
    assert dataset.check_checksum(path).level == "warning"
    dataset.write_checksum(path)
    assert dataset.check_checksum(path) is None
    path.write_text(path.read_text() + "\n")
    assert dataset.check_checksum(path).level == "error"


# --- the shipped pilot data -------------------------------------------------

PILOT = Path(__file__).resolve().parents[3] / "datasets/benchmark/pilot_v0.1.0.jsonl"


@pytest.fixture(scope="module")
def pilot():
    return dataset.load_items(PILOT)


def test_pilot_is_complete_and_honestly_labelled(pilot):
    assert dataset.check_checksum(PILOT) is None
    assert messages(pilot) == []
    assert len({i.task_id for i in pilot}) == 20
    assert all(i.synthetic and i.validation_status == "unverified" for i in pilot)
    assert not any(i.reviewers for i in pilot)


def test_pilot_python_answers_are_what_python_prints(pilot):
    programs = [
        i
        for i in pilot
        if "code_context" in i.tags
        and i.evaluation_type in {EvaluationType.NUMERIC, EvaluationType.EXACT_MATCH}
    ]
    assert len(programs) == 8
    for item in programs:
        out = io.StringIO()
        with redirect_stdout(out):
            exec(item.context, {})  # our own three-line fixtures, never model output
        assert out.getvalue().strip() == item.reference_answer


def test_pilot_arithmetic_answers():
    assert 200 - (4 * 35 + 3 * 12) == 24
    assert 100 * (3 + 12) / (3 + 5 + 12) == 75
