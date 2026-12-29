import json

import darikit
import pytest
from darikit import InvalidOptionError, Lexicon, LexiconError, default_lexicon, lookup, search

BASE = {
    "id": "prs_000001",
    "lemma": "موتر",
    "english_glosses": ["car"],
    "part_of_speech": "noun",
    "domain": "transport",
    "sources": [{"type": "model_drafted", "detail": "test"}],
    "license": "CC-BY-4.0",
}


def write(tmp_path, *records):
    path = tmp_path / "lex.jsonl"
    path.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in records) + "\n\n", "utf-8")
    return path


def test_shipped_data_makes_no_unsupported_claims():
    lexicon = default_lexicon()
    assert lexicon.entries and lexicon.expressions
    for item in (*lexicon.entries, *lexicon.expressions):
        assert item.validation_status == "unverified"
        assert not item.reviewers and item.last_reviewed is None
        assert {s.type for s in item.sources} == {"model_drafted"}
    assert not any(e.examples or e.regional_notes for e in lexicon.entries)


def test_exact_normalized_and_stem_matches():
    assert [(m.entry.lemma, m.match_type) for m in lookup("پوهنتون")] == [("پوهنتون", "exact")]
    assert lookup("كچالو")[0].match_type == "normalized"
    assert lookup("پوهنتون\u200cها")[0].match_type == "stem"
    assert lookup("څارنوالی")[0].entry.lemma == "سارنوالی"
    assert lookup("ناموجود") == []


def test_unattached_endings_are_not_guessed():
    # Without a joiner, ها may be part of the word.
    assert lookup("پوهنتونها") == []


def test_fuzzy_is_opt_in_and_reports_similarity():
    assert lookup("پوهنتن") == []
    match = lookup("پوهنتن", fuzzy=True)[0]
    assert match.entry.lemma == "پوهنتون"
    assert match.match_type == "fuzzy" and 0.8 <= match.similarity < 1
    with pytest.raises(InvalidOptionError):
        lookup("x", cutoff=0)


def test_search_covers_every_language():
    for query in ("hospital", "بیمارستان", "shafakhana", "شفاخانه"):
        assert "شفاخانه" in [e.lemma for e in search(query)]
    assert search("  ") == []


def test_field_getters():
    assert darikit.get_equivalents("پوهنتون") == ["دانشگاه"]
    assert darikit.get_variants("سمستر") == ["سیمستر"]
    assert darikit.get_examples("پوهنتون") == []
    assert darikit.get_register("پوهنتون") is None
    assert darikit.get_register("ناموجود") is None
    assert {e.domain for e in darikit.get_domain_terms("health")} == {"health"}
    with pytest.raises(InvalidOptionError, match="education"):
        darikit.get_domain_terms("astrology")


@pytest.mark.parametrize(
    ("change", "message"),
    [
        ({"id": "x1"}, "id"),
        ({"surprise": 1}, "surprise"),
        ({"sources": []}, "sources"),
        ({"validation_status": "approved"}, "requires a reviewer"),
        ({"iranian_markers": ["ماشین"]}, "iranian_markers"),
        ({"english_glosses": []}, "english_glosses"),
    ],
)
def test_invalid_records_name_the_line(tmp_path, change, message):
    path = write(tmp_path, BASE, {**BASE, "id": "prs_000002", "lemma": "بس", **change})
    with pytest.raises(LexiconError, match=r"lex\.jsonl:2") as error:
        Lexicon.from_files(path)
    assert message in str(error.value)


def test_duplicates_are_rejected_but_senses_are_not(tmp_path):
    with pytest.raises(LexiconError, match="duplicate id"):
        Lexicon.from_files(write(tmp_path, BASE, {**BASE, "lemma": "بس"}))
    with pytest.raises(LexiconError, match="duplicate lemma"):
        Lexicon.from_files(write(tmp_path, BASE, {**BASE, "id": "prs_000002"}))
    second = {**BASE, "id": "prs_000002", "english_glosses": ["engine"]}
    assert len(Lexicon.from_files(write(tmp_path, BASE, second)).lookup("موتر")) == 2


def test_register_is_none_when_senses_disagree(tmp_path, monkeypatch):
    second = {**BASE, "id": "prs_000002", "english_glosses": ["x"], "usage_register": "formal"}
    lexicon = Lexicon.from_files(write(tmp_path, BASE, second))
    monkeypatch.setattr("darikit.lexicon.default_lexicon", lambda: lexicon)
    assert darikit.get_register("موتر") is None


def test_reviewed_entry_is_accepted(tmp_path):
    record = {**BASE, "validation_status": "approved", "reviewers": ["r1"]}
    assert Lexicon.from_files(write(tmp_path, record)).entries[0].reviewers == ("r1",)
