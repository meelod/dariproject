import json

import pytest
from darikit.cli import app
from typer.testing import CliRunner

runner = CliRunner()


def run(*args, **kwargs):
    return runner.invoke(app, list(args), **kwargs)


def test_normalize_reports_changes_on_stderr():
    result = run("normalize", "كتاب")
    assert result.exit_code == 0
    assert result.stdout == "کتاب\n"
    assert "arabic_kaf: 1" in result.stderr
    assert run("normalize", "--aggressive", "۱۲").stdout == "12\n"
    assert json.loads(run("normalize", "--json", "كتاب").stdout)["original"] == "كتاب"


def test_tokenize_and_stdin():
    assert run("tokenize", "-", input="بلی.").stdout == "0\t3\tword\tبلی\n3\t4\tpunct\t.\n"
    assert (
        len(json.loads(run("tokenize", "--json", "--split-compounds", "می\u200cروم").stdout)) == 2
    )


def test_lookup():
    result = run("lookup", "پوهنتون")
    assert result.exit_code == 0
    assert "university" in result.stdout and "Status: unverified" in result.stdout
    assert "Note:" in run("lookup", "صنف").stdout
    missing = run("lookup", "پوهنتن")
    assert missing.exit_code == 1 and "--fuzzy" in missing.stderr
    assert "Similar spelling" in run("lookup", "--fuzzy", "پوهنتن").stdout
    assert run("lookup", "--fuzzy", "xyz").exit_code == 1
    assert json.loads(run("lookup", "--json", "پوهنتون").stdout)[0]["match_type"] == "exact"


def test_explain():
    result = run("explain", "مانده نباشی در پوهنتون")
    assert "Intended:" in result.stdout and "university" in result.stdout
    assert run("explain", "xyz").exit_code == 1
    assert json.loads(run("explain", "--json", "به چشم").stdout)["expressions"]


def test_transliterate():
    result = run("transliterate", "پوهنتون")
    assert "pohantoon (lexicon)" in result.stdout
    assert "Note:" in run("transliterate", "قلم").stderr
    assert json.loads(run("transliterate", "--json", "قلم").stdout)["direction"] == "to_latin"
    bad = run("transliterate", "x", "--candidates", "0")
    assert bad.exit_code == 2 and "max_candidates" in bad.stderr


def test_detect():
    assert run("detect", "پوهنتون").stdout.startswith("insufficient_evidence\n  prs: پوهنتون")
    assert json.loads(run("detect", "--json", "x").stdout)["confidence"] is None


@pytest.mark.parametrize("content", ["{}", "not json"])
def test_validate_lexicon_rejects_bad_files(tmp_path, content):
    path = tmp_path / "bad.jsonl"
    path.write_text(content, "utf-8")
    result = run("validate-lexicon", str(path))
    assert result.exit_code == 2 and "bad.jsonl:1" in result.stderr


def test_validate_lexicon():
    assert "no human review" in run("validate-lexicon").stdout
    assert run("validate-lexicon", "/no/such/file").exit_code == 2
