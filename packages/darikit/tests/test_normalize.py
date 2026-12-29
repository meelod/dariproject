import pytest
from darikit import InvalidOptionError, normalize
from hypothesis import given
from hypothesis import strategies as st

MODES = ["conservative", "aggressive"]
# Characters the rules act on, so random strings actually exercise them.
TRICKY = "كيىکیـ\u200c\u200b\u200f\u00a0 \t\nآآخوب?؟,،;۱١1ًَّٔﻻﮐ﷼ښېۍګ\ufeffa.é\u0301"
texts = st.one_of(st.text(), st.text(alphabet=TRICKY, max_size=40))


@pytest.mark.parametrize("mode", MODES)
@given(text=texts)
def test_idempotent(mode, text):
    once = normalize(text, mode)
    assert normalize(once, mode) == once


@pytest.mark.parametrize("mode", MODES)
@given(text=texts)
def test_metadata_is_consistent(mode, text):
    result = normalize(text, mode, return_metadata=True)
    assert result.original == text
    assert result.text == normalize(text, mode)
    assert len(result.spans) == len(result.text)
    assert all(0 <= s < e <= len(text) for s, e in result.spans)
    assert list(result.spans) == sorted(result.spans)
    assert bool(result.transformations) or result.text == text


@pytest.mark.parametrize("mode", MODES)
def test_pashto_letters_survive(mode):
    # Hazm 0.12.1's Normalizer turned پښتو into پستو‌ی in a comparison run.
    pashto = "پښتو ژبه ټولې ډېر ړنګ ږغ ڼ څوک ځای ګډ ۍ ې ۀ"
    assert normalize(pashto, mode) == pashto


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        ("كتاب", "کتاب"),
        ("ياد", "یاد"),
        ("ا\u0653ب", "آب"),
        ("ﻻله", "لاله"),
        ("کـــتاب", "کتاب"),
        ("\ufeffسلام\u200b", "سلام"),
        ("  سلام \u00a0 دنیا\t", "سلام دنیا"),
        ("خانه\u200c ها", "خانه ها"),
        ("می\u200c\u200cروم", "می\u200cروم"),
        ("خط\nدوم", "خط\nدوم"),
        # Kept in conservative mode:
        ("مُعَلِّم ۱۲ خوووب?", "مُعَلِّم ۱۲ خوووب?"),
        ("عيسى", "عیسى"),
        ("۵۰ ﷼", "۵۰ ﷼"),
        ("abc\u200f", "abc\u200f"),
    ],
)
def test_conservative(source, expected):
    assert normalize(source) == expected


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        ("مُعَلِّم", "معلم"),
        ("۱۲ و ١٢", "12 و 12"),
        ("خوووب", "خوب"),
        ("موسی، مدد", "موسی، مدد"),
        ("چرا? بلی, نه;", "چرا؟ بلی، نه؛"),
        ("why? a,b", "why? a,b"),
        ("عيسى", "عیسی"),
        ("aaa 111", "aaa 111"),
        ("abc\u200f", "abc"),
    ],
)
def test_aggressive(source, expected):
    assert normalize(source, "aggressive") == expected


def test_vocabulary_is_never_replaced():
    text = "دانشگاه و پوهنتون هر دو باقی می‌مانند"
    assert normalize(text) == text


def test_transformations_and_reversibility():
    result = normalize("كاك  ا\u0653ب", return_metadata=True)
    by_rule = {t.rule: t for t in result.transformations}
    assert by_rule["arabic_kaf"].count == 2
    assert not by_rule["arabic_kaf"].reversible
    assert by_rule["unicode_nfc"].reversible
    assert by_rule["whitespace"].count == 1


def test_original_span_projects_back():
    source = "  کـــتاب خوب"
    result = normalize(source, return_metadata=True)
    start = result.text.index("کتاب")
    s, e = result.original_span(start, start + 4)
    assert source[s:e] == "کـــتاب"
    with pytest.raises(InvalidOptionError):
        result.original_span(3, 3)


def test_unknown_mode():
    with pytest.raises(InvalidOptionError, match="mode"):
        normalize("x", "wild")
