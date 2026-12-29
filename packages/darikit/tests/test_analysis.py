import pytest
from darikit import (
    InvalidOptionError,
    Lexicon,
    LexiconEntry,
    build_context,
    detect_variety,
    explain,
    suggest_adaptations,
    transliterate,
)
from darikit.transliterate import phonetic_key


def entry(number, lemma, gloss, equivalents=(), **extra):
    return LexiconEntry(
        id=f"prs_{number:06d}", lemma=lemma, english_glosses=(gloss,),
        iranian_persian_equivalents=tuple(equivalents), part_of_speech="noun", domain="general",
        sources=({"type": "model_drafted", "detail": "test"},), license="CC-BY-4.0", **extra,
    )  # fmt: skip


# --- variety ---------------------------------------------------------------


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("من به پوهنتون می‌روم.", "insufficient_evidence"),
        ("پوهنتون، پوهنتون و پوهنتون", "insufficient_evidence"),
        ("پوهنتون چوکی ندارد", "prs"),
        ("دانشگاه نزدیک بیمارستان‌ها است", "pes"),
        ("شفاخانه نزدیک دانشگاه است", "mixed"),
        ("این کتاب خوب است", "insufficient_evidence"),
        ("The university hospital", "insufficient_evidence"),
        ("", "insufficient_evidence"),
    ],
)
def test_detect_variety(text, expected):
    result = detect_variety(text)
    assert result.classification == expected
    assert result.confidence is None
    assert all(text[e.start : e.end] == e.text for e in result.evidence)


def test_abstention_threshold_is_configurable():
    assert detect_variety("پوهنتون", min_markers=1).classification == "prs"
    with pytest.raises(InvalidOptionError):
        detect_variety("x", min_markers=0)


# --- adaptation ------------------------------------------------------------


def test_adaptation_skips_quotes_and_keeps_endings_outside_the_span():
    text = "دانشجو در «دانشگاه تهران» از بیمارستان\u200cها گفت"
    found = suggest_adaptations(text)
    assert [(s.original, s.replacements) for s in found] == [
        ("دانشجو", ("محصل",)),
        ("بیمارستان", ("شفاخانه",)),
    ]
    assert all(text[s.start : s.end] == s.original and s.confidence is None for s in found)
    assert any("no Dari speaker" in w for w in found[0].warnings)


def test_adaptation_warns_when_the_word_is_shared():
    (found,) = suggest_adaptations("پول ندارم")
    assert any("also used in Dari" in w for w in found.warnings)


def test_adaptation_passes_on_entry_notes():
    (found,) = suggest_adaptations("ماشین دارم")
    assert "ماشین means machine in Dari." in found.warnings


def test_adaptation_treats_spaced_and_joined_markers_alike():
    for text in ("سیب زمینی", "سیب\u200cزمینی"):
        (found,) = suggest_adaptations(text)
        assert not any("also used in Dari" in w for w in found.warnings)


def test_adaptation_to_iranian_persian():
    (found,) = suggest_adaptations("پوهنتون", target="pes")
    assert found.replacements == ("دانشگاه",)
    assert suggest_adaptations("PDF https://a.org", target="pes") == []
    with pytest.raises(InvalidOptionError):
        suggest_adaptations("x", target="tgk")


def test_ambiguous_words_are_withheld_unless_asked_for():
    lexicon = Lexicon([entry(1, "الف", "one", ["ج"]), entry(2, "ب", "two", ["ج"])])
    assert suggest_adaptations("ج", lexicon=lexicon) == []
    (found,) = suggest_adaptations("ج", preserve_meaning=False, lexicon=lexicon)
    assert found.replacements == ("الف", "ب")
    assert any("several recorded senses" in w for w in found.warnings)


def test_no_suggestion_without_an_equivalent_or_for_the_same_word():
    lexicon = Lexicon([entry(1, "الف", "one"), entry(2, "ب", "two", ["ب"])])
    assert suggest_adaptations("الف ب", target="pes", lexicon=lexicon) == []


# --- explanation and context -----------------------------------------------


def test_explain_finds_expressions_inside_text():
    result = explain("سلام، مانده نباشید! پوهنتون کجاست؟")
    assert [x.expression for x in result.expressions] == ["مانده نباشی"]
    assert "پوهنتون" in [e.lemma for e in result.terms]
    assert result.found and not explain("xyz").found


@pytest.mark.parametrize(
    "query",
    ["Where is the university?", "دانشگاه کجاست", "پوهنتون\u200cها", "pohantoon da kuja as"],
)
def test_context_matches_any_language(query):
    context = build_context(query)
    assert "پوهنتون" in [t.lemma for t in context.terms]
    assert "پوهنتون: university (Iranian Persian: دانشگاه)" in context.text


def test_context_respects_order_and_limit():
    query = "hospital, airport and university"
    assert [t.lemma for t in build_context(query).terms] == ["شفاخانه", "میدان هوایی", "پوهنتون"]
    assert len(build_context(query, max_terms=1).terms) == 1


def test_context_is_empty_when_nothing_matches():
    context = build_context("xyz")
    assert context.text == "" and context.terms == ()


def test_context_ignores_romanized_lookalikes_in_english():
    # "but" and "left" sound like recorded Dari words.
    assert build_context("What is left of the cake but the crumbs?").terms == ()


def test_context_includes_expressions():
    assert "mutual" in build_context("دل به دل راه دارد").text


def test_context_spaced_and_joined_spellings_match():
    for text in ("سیب زمینی", "سیب\u200cزمینی"):
        assert [t.lemma for t in build_context(text).terms] == ["کچالو"]


def test_context_options():
    with pytest.raises(InvalidOptionError):
        build_context("x", target_language="pes")
    with pytest.raises(InvalidOptionError):
        build_context("x", max_terms=0)


# --- transliteration -------------------------------------------------------


def test_lexicon_candidates_come_first():
    result = transliterate("پوهنتون")
    assert result.direction == "to_latin"
    methods = [c.method for c in result.words[0].candidates]
    assert methods == sorted(methods) and methods[0] == "lexicon"
    assert result.ambiguous


def test_to_dari_offers_letters_that_sound_alike():
    result = transliterate("sad", max_candidates=20)
    texts = {c.text for c in result.words[0].candidates}
    assert {"سد", "صد"} <= texts
    assert result.direction == "to_dari" and result.warnings


@pytest.mark.parametrize("spelling", ["pohantoon", "pohantun", "Pohantūn", "POHANTOUN"])
def test_informal_spellings_reach_the_lexicon(spelling):
    assert transliterate(spelling).words[0].candidates[0].text == "پوهنتون"


def test_unwritten_vowels_are_not_invented():
    result = transliterate("قلم")
    assert result.words[0].candidates[0].text == "qlm"
    assert "short vowels" in result.warnings[0]


def test_written_marks_and_endings_are_used():
    assert transliterate("قَلَم").words[0].candidates[0].text == "qalam"
    assert transliterate("پوهنتون\u200cها").words[0].candidates[0].text.endswith("-hā")


def test_other_script_passes_through_with_layout():
    result = transliterate("فایل  PDF، ۱۲", "to_latin")
    assert "  PDF، ۱۲" in result.text
    assert result.words[1].candidates[0].method == "unchanged"
    assert not result.words[1].ambiguous
    assert transliterate("", "to_dari").warnings == ()


def test_candidate_limit_is_reported():
    word = transliterate("mazaristan", max_candidates=2).words[0]
    assert len(word.candidates) == 2 and word.truncated


def test_transliterate_options():
    with pytest.raises(InvalidOptionError):
        transliterate("x", "sideways")
    with pytest.raises(InvalidOptionError):
        transliterate("x", max_candidates=0)


def test_phonetic_key_keeps_distinct_words_apart():
    assert phonetic_key("khaana") == phonetic_key("khanah")
    assert phonetic_key("shagerd") == phonetic_key("shagird")
    assert phonetic_key("motar") != phonetic_key("maktab")
