import json
from html.parser import HTMLParser
from pathlib import Path
from typing import Any

import pytest
from dariaccess.review import (
    ReviewImportError,
    ReviewRecord,
    content_hash,
    export_packet,
    import_reviews,
    summarize_reviews,
)
from dariaccess.schema import BenchmarkItem


def make(n: int, language: str = "prs", **extra: Any) -> BenchmarkItem:
    fields: dict[str, Any] = {
        "task_id": f"DA_PUB_{n:04}", "version": "0.1.0", "domain": "public_services",
        "subdomain": "x", "difficulty": "introductory", "original_language": "eng",
        "derivation": "authored" if language == "eng" else "translated", "language": language,
        "script": "Latn" if language == "eng" else "Arab", "prompt": f"پرسش {n}",
        "reference_answer": "x", "evaluation_type": "exact_match", "source": "test fixture",
        "license": "Apache-2.0", "provenance": "model_drafted", "synthetic": True,
        "validation_status": "unverified", "split": "pilot",
    }  # fmt: skip
    return BenchmarkItem(**(fields | extra))


class Page(HTMLParser):
    def __init__(self, text: str) -> None:
        super().__init__()
        self.tags: list[tuple[str, dict[str, str | None]]] = []
        self.feed(text)

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        self.tags.append((tag, dict(attrs)))

    def items(self) -> list[str | None]:
        return [a["data-item"] for _, a in self.tags if "data-item" in a]


def test_packet_is_self_contained_escaped_and_directional(tmp_path: Path) -> None:
    hostile = "</script><script>alert(1)</script><img src=x onerror=alert(1)>"
    items = [
        make(1, prompt=hostile, context=hostile, evaluation_type="multiple_choice",
             options={"A": hostile, "B": "ب"}, reference_answer="A", acceptable_answers=[hostile]),
        make(2, evaluation_type="required_facts", prohibited_inferences=[hostile],
             required_facts=[{"id": "f", "any_of": [hostile]}]),
        make(3, "eng"),
    ]  # fmt: skip
    path = tmp_path / "packet.html"
    export_packet(items, path, "R01", 7, sources=[make(1, "eng", prompt="Original question")])
    text = path.read_text(encoding="utf-8")
    page = Page(text)
    tags = [t for t, _ in page.tags]
    assert tags.count("script") == 2 and "img" not in tags and "link" not in tags
    assert not [a for _, a in page.tags if a.keys() & {"src", "href", "action", "onerror"}]
    assert "http://" not in text and "https://" not in text
    directions = {a["lang"]: a["dir"] for _, a in page.tags if a.get("class") == "text"}
    assert directions == {"prs-Arab": "rtl", "eng-Latn": "ltr"}
    assert "drafted by an AI system and are unverified" in text
    assert "Original question" in text and tags.count("details") == 1
    # Every labelled control exists.
    ids = {a["id"] for _, a in page.tags if "id" in a}
    assert {a["for"] for t, a in page.tags if t == "label" and "for" in a} <= ids


def test_order_is_random_but_reproducible(tmp_path: Path) -> None:
    items = [make(n) for n in range(1, 21)]
    orders = {}
    for name, order, reviewer, seed in [
        ("a", items, "R01", 1), ("b", items[::-1], "R01", 1),
        ("c", items, "R02", 1), ("d", items, "R01", 2),
    ]:  # fmt: skip
        packet = export_packet(order, tmp_path / name, reviewer, seed)
        orders[name] = (packet, Page((tmp_path / name).read_text(encoding="utf-8")).items())
    assert orders["a"] == orders["b"]
    assert len({tuple(o) for _, o in orders.values()}) == 3
    assert sorted(orders["a"][1]) == [i.item_id for i in items] != orders["a"][1]


@pytest.mark.parametrize("reviewer", ["", "someone@example.org", "First Last", "x" * 33, "R01\n"])
def test_reviewer_id_must_be_a_code(tmp_path: Path, reviewer: str) -> None:
    with pytest.raises(ValueError, match="anonymous"):
        export_packet([make(1)], tmp_path / "p", reviewer, 0)


def test_empty_or_duplicate_packets_are_refused(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="no items"):
        export_packet([], tmp_path / "p", "R01", 0)
    with pytest.raises(ValueError, match="duplicate"):
        export_packet([make(1), make(1)], tmp_path / "p", "R01", 0)


def review(item: BenchmarkItem, reviewer: str = "R01", **extra: Any) -> dict[str, Any]:
    return {
        "reviewer_id": reviewer, "item_id": item.item_id, "content_hash": content_hash(item),
        "decision": "approve",
    } | extra  # fmt: skip


def returned(path: Path, reviews: list[dict[str, Any]], **extra: Any) -> Path:
    data = {
        "format": "dariaccess-review/1", "packet_id": "p", "reviewer_id": "R01",
        "consent": True, "reviews": reviews,
    } | extra  # fmt: skip
    path.write_text(json.dumps(data), encoding="utf-8")
    return path


def test_import_returns_records_and_leaves_items_alone(tmp_path: Path) -> None:
    items = [make(1), make(2)]
    before = [i.model_dump() for i in items]
    fix = review(items[1], decision="correct", correction="بهتر", flags=["unnatural_wording"])
    records = import_reviews(returned(tmp_path / "r", [review(items[0]), fix]), items)
    assert [r.decision for r in records] == ["approve", "correct"]
    assert [i.model_dump() for i in items] == before


@pytest.mark.parametrize(
    ("change", "message"),
    [
        ({"content_hash": "0"}, "changed after"),
        ({"item_id": "DA_PUB_0099:prs_Arab"}, "unknown item"),
        ({"reviewer_id": "R02"}, "differs"),
        ({"decision": "correct", "correction": " "}, "needs corrected text"),
        ({"decision": "fine"}, "not a valid review file"),
    ],
)
def test_import_refuses_bad_reviews(tmp_path: Path, change: dict[str, str], message: str) -> None:
    item = make(1)
    path = returned(tmp_path / "r", [review(item, **change)])
    with pytest.raises(ReviewImportError, match=message):
        import_reviews(path, [item])


def test_import_refuses_bad_files(tmp_path: Path) -> None:
    item = make(1)
    with pytest.raises(ReviewImportError, match="consent"):
        import_reviews(returned(tmp_path / "a", [review(item)], consent=False), [item])
    with pytest.raises(ReviewImportError, match="twice"):
        import_reviews(returned(tmp_path / "b", [review(item), review(item)]), [item])
    (tmp_path / "c").write_text("not json")
    with pytest.raises(ReviewImportError, match="not a valid"):
        import_reviews(tmp_path / "c", [item])


def test_stale_review_detected_after_edit_but_not_after_metadata_change(tmp_path: Path) -> None:
    item = make(1)
    path = returned(tmp_path / "r", [review(item)])
    assert import_reviews(path, [item.model_copy(update={"tags": ["x"]})])
    with pytest.raises(ReviewImportError, match="changed after"):
        import_reviews(path, [item.model_copy(update={"prompt": "edited"})])


def test_summary_by_hand() -> None:
    one, two, three = make(1), make(2), make(3)
    records = [
        ReviewRecord(**review(one)),
        ReviewRecord(**review(one, "R02")),
        ReviewRecord(**review(two, flags=["unnatural_wording"])),
        ReviewRecord(**review(two, "R02", decision="reject", flags=["unnatural_wording"])),
        ReviewRecord(**review(three, decision="dispute")),
    ]
    summary = summarize_reviews(records)
    assert (summary.n_reviewers, summary.n_items, summary.n_multiply_reviewed) == (2, 3, 2)
    assert summary.unanimous_share == 0.5
    # Pairable values: approve x3, reject x1. Do = 2/4, De = 2*3*1/(4*3): alpha = 0.
    assert summary.krippendorff_alpha == pytest.approx(0.0)
    assert summary.disputed == [two.item_id, three.item_id]
    assert summary.items[1].flags == {"unnatural_wording": 2}
    with pytest.raises(ValueError, match="more than once"):
        summarize_reviews([records[0], records[0]])
    empty = summarize_reviews([])
    assert (empty.unanimous_share, empty.krippendorff_alpha) == (None, None)
