"""Compare DariKit's tokenizer with Hazm's on a few hand-written sentences.

    uv run python scripts/compare_tokenizers.py             # DariKit only
    uv run --with hazm python scripts/compare_tokenizers.py # both

This shows behaviour on chosen cases. It is not an accuracy benchmark: there is
no gold-standard Dari segmentation here to score against.
"""

from __future__ import annotations

from importlib import metadata

from darikit import normalize, tokenize

CASES = {
    "plain sentence": "من به پوهنتون می‌روم.",
    "decimal": "نمره ۱۲٫۵ گرفتم.",
    "email and URL": "به a.b@example.org یا https://example.org/a?b=1 بنویسید.",
    "mixed script": "فایل report را download کنید.",
    "joined ending": "پوهنتون‌ها باز شدند.",
    "compound verb": "شاگردان آمده بودند.",
}


def spans_hold(text: str, tokens: list[str]) -> bool:
    """Can every token be found, in order, unchanged in the source?"""
    cursor = 0
    for token in tokens:
        cursor = text.find(token, cursor)
        if cursor < 0:
            return False
        cursor += len(token)
    return True


def main() -> None:
    try:
        from hazm import Normalizer, WordTokenizer
    except ImportError:
        hazm_tokenizer = hazm_normalizer = None
        print("Hazm is not installed; showing DariKit only.\n")
    else:
        hazm_tokenizer, hazm_normalizer = WordTokenizer(), Normalizer()
        print(f"Hazm {metadata.version('hazm')}, default settings\n")

    for name, text in CASES.items():
        print(f"{name}: {text}")
        rows = {"DariKit": [t.text for t in tokenize(text)]}
        if hazm_tokenizer:
            rows["Hazm"] = hazm_tokenizer.tokenize(text)
        for label, tokens in rows.items():
            note = "" if spans_hold(text, tokens) else "   (tokens differ from the source text)"
            print(f"  {label:8}{' | '.join(tokens)}{note}")
    pashto = "پښتو"
    print(f"normalizing {pashto}:")
    print(f"  DariKit {normalize(pashto)}")
    if hazm_normalizer:
        print(f"  Hazm    {hazm_normalizer.normalize(pashto)}")
        print(
            "\nHazm joins multi-word verbs, and also offers stemming, lemmatization, tagging and\n"
            "parsing for Iranian Persian. DariKit has none of these. DariKit keeps numbers, URLs\n"
            "and emails whole and gives source offsets."
        )


if __name__ == "__main__":
    main()
