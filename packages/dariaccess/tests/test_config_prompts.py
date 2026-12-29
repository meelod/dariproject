from __future__ import annotations

from pathlib import Path

import pytest
from dariaccess.config import ConfigError, load_config
from dariaccess.prompts import Intervention, applies, build_prompt, render_task
from dariaccess.schema import Condition, ResponseRecord
from dariaccess.scoring import score
from darikit import build_context

BASE = """
name: t
dataset: data/d.jsonl
output_dir: out
model: {provider: mock, model: mock}
"""


def config_file(tmp_path: Path, text: str) -> Path:
    path = tmp_path / "c.yaml"
    path.write_text(text, encoding="utf-8")
    return path


def test_paths_resolve_against_config_file(tmp_path):
    config = load_config(config_file(tmp_path, BASE))
    assert config.dataset == (tmp_path / "data/d.jsonl").resolve()
    assert config.interventions == [Intervention.BASELINE]
    assert len(config.conditions) == 4


@pytest.mark.parametrize(
    ("text", "message"),
    [
        ("a: [", "not valid YAML"),
        ("name: t", "dataset: Field required"),
        (BASE + "typo: 1", "typo"),
        (BASE.replace("provider: mock", "provider: hal"), "model.provider"),
    ],
)
def test_bad_config(tmp_path, text, message):
    with pytest.raises(ConfigError, match=message):
        load_config(config_file(tmp_path, text))


def test_missing_config(tmp_path):
    with pytest.raises(ConfigError, match="not found"):
        load_config(tmp_path / "none.yaml")


def external(extra: str = "", tail: str = "") -> str:
    model = "{provider: openai_compatible, model: m, base_url: 'https://api.example.org/v1'" + extra
    return BASE.replace("{provider: mock, model: mock", model) + tail


def test_external_endpoint_needs_consent_and_prices(tmp_path):
    with pytest.raises(ConfigError, match="allow_external"):
        load_config(config_file(tmp_path, external()))
    with pytest.raises(ConfigError, match="pricing"):
        load_config(config_file(tmp_path, external(", allow_external: true")))
    prices = "pricing: {input_per_mtok_usd: 1, output_per_mtok_usd: 2, source: test}"
    assert load_config(config_file(tmp_path, external(", allow_external: true", prices)))


@pytest.mark.parametrize("host", ["localhost", "127.0.0.1", "[::1]"])
def test_local_endpoint_needs_no_consent(tmp_path, host):
    text = external().replace("https://api.example.org", f"http://{host}:8080")
    assert not load_config(config_file(tmp_path, text)).model.is_external


def test_render_orders_parts_and_keeps_labels(make_item):
    item = make_item(
        evaluation_type="multiple_choice",
        options={"A": "three", "B": "four"},
        reference_answer="B",
        context="Doc.",
    )
    assert render_task(item) == (
        "Doc.\n\nWhat is 2 + 2?\n\nA) three\nB) four\n\n"
        "Answer with only the letter of the correct option."
    )


def test_prompt_never_contains_reference(make_item):
    item = make_item(
        evaluation_type="human_rubric",
        rubric_id="r",
        reference_answer="SECRET",
        language="prs",
        script="Arab",
    )
    for intervention in Intervention:
        prompt = build_prompt(item, intervention)
        assert "SECRET" not in prompt.system + prompt.user


def test_interventions_change_only_the_system_prompt(make_item):
    item = make_item(language="prs", script="Arab", prompt="پوهنتون در کجاست؟")
    baseline = build_prompt(item, Intervention.BASELINE)
    explicit = build_prompt(item, Intervention.EXPLICIT_LANGUAGE)
    lexicon = build_prompt(item, Intervention.LEXICON_ASSISTED)
    assert baseline.system == ""
    assert "Afghan Dari" in explicit.system
    assert "پوهنتون" in lexicon.system
    assert lexicon.lexicon_terms
    assert baseline.user == explicit.user == lexicon.user


def test_lexicon_applies_only_to_dari(make_item):
    assert {c for c in Condition if applies(Intervention.LEXICON_ASSISTED, c)} == {
        Condition.DARI,
        Condition.ROMANIZED_DARI,
    }
    with pytest.raises(ValueError, match="does not apply"):
        build_prompt(make_item(), Intervention.LEXICON_ASSISTED)


@pytest.mark.parametrize(
    ("language", "script", "cue"),
    [
        ("eng", "Latn", "Answer"),
        ("prs", "Arab", "جواب"),
        ("pes", "Arab", "پاسخ"),
        ("prs", "Latn", "Jawab"),
    ],
)
def test_requested_numeric_format_is_what_the_scorer_reads(make_item, language, script, cue):
    item = make_item(language=language, script=script, reference_answer="24")
    assert f"{cue}: <" in render_task(item)
    record = ResponseRecord(
        run_id="r", item_id=item.item_id, task_id=item.task_id, condition=item.condition,
        intervention="baseline", domain=item.domain, difficulty=item.difficulty, provider="p",
        model="m", system_prompt="", user_prompt="", parameters={}, seed=0, timestamp="",
        response_text=f"4 × 35 = 140\n3 × 12 = 36\n200 - 176 = 24\n\n**{cue}: ۲۴**",
    )  # fmt: skip
    assert score(item, record).correct


def test_lexicon_context_never_explains_an_expression(make_item):
    # Regression: DariKit knows this proverb, and its meaning is the answer.
    prompt = "معنای «قطره قطره دریا می‌شود» چیست؟"
    assert build_context(prompt).expressions
    item = make_item(language="prs", script="Arab", prompt=prompt)
    assert build_prompt(item, Intervention.LEXICON_ASSISTED).system == ""
