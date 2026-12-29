import pytest
from darikit import InvalidOptionError, TokenKind, sentences, tokenize
from hypothesis import given
from hypothesis import strategies as st


def pairs(text, **kwargs):
    return [(t.text, t.kind.value) for t in tokenize(text, **kwargs)]


@given(st.one_of(st.text(), st.text(alphabet="سلامی\u200c۱۲٫.@:/ abhtps\n«»َ")))
def test_spans_are_exact_and_only_whitespace_is_dropped(text):
    cursor = 0
    for t in tokenize(text):
        assert text[t.start : t.end] == t.text
        assert text[cursor : t.start].strip() == ""
        assert t.end > t.start
        cursor = t.end
    assert text[cursor:].strip() == ""


# Hazm 0.12.1 split each of these into several tokens in a comparison run.
@pytest.mark.parametrize(
    ("text", "kind"),
    [
        ("a.b@example.org", "email"),
        ("https://example.org/a?b=1", "url"),
        ("www.example.org/x", "url"),
        ("۱۲٫۵", "number"),
        ("1,250.75", "number"),
        ("۱۴۰۵/۱۰/۰۸", "number"),
        ("می\u200cروم", "word"),
        ("پوهنتون\u200cها", "word"),
        ("مُعَلِّم", "word"),
        ("پښتو", "word"),
        ("don't", "word"),
        ("e-mail", "word"),
        ("café", "word"),
        ("...", "punct"),
        ("😀", "other"),
    ],
)
def test_single_tokens(text, kind):
    assert pairs(text) == [(text, kind)]


def test_mixed_sentence():
    assert pairs("فایل PDF را (از https://a.org/x) گرفتم؛ ۵۰٪ شد.") == [
        ("فایل", "word"), ("PDF", "word"), ("را", "word"), ("(", "punct"), ("از", "word"),
        ("https://a.org/x", "url"), (")", "punct"), ("گرفتم", "word"), ("؛", "punct"),
        ("۵۰", "number"), ("٪", "punct"), ("شد", "word"), (".", "punct"),
    ]  # fmt: skip


def test_digits_do_not_join_words():
    assert pairs("صنف۱۲") == [("صنف", "word"), ("۱۲", "number")]


def test_split_compounds():
    tokens = tokenize("او می\u200cرود.", compounds="split")
    assert [(t.text, t.start, t.end) for t in tokens] == [
        ("او", 0, 2), ("می", 3, 5), ("رود", 6, 9), (".", 9, 10),
    ]  # fmt: skip
    assert tokens[1].kind is TokenKind.WORD
    with pytest.raises(InvalidOptionError):
        tokenize("x", compounds="maybe")


def test_sentences():
    text = "سلام. «چطور استی؟» نمره ۳.۵ شد!\n\nبلی"
    found = sentences(text)
    assert [s.text for s in found] == ["سلام.", "«چطور استی؟»", "نمره ۳.۵ شد!", "بلی"]
    assert all(text[s.start : s.end] == s.text for s in found)
    assert sentences(" \n ") == []
