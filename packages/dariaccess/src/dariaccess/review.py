"""Offline review packets for native speakers.

A packet is one HTML file that makes no network requests. The reviewer
downloads their answers as JSON and sends that file back. Importing yields
records only: changing an item's validation status stays a separate,
deliberate human decision.
"""

from __future__ import annotations

import hashlib
import html
import json
import random
import re
from collections import Counter
from collections.abc import Sequence
from pathlib import Path
from typing import Literal, Self

from pydantic import BaseModel, ConfigDict, Field, ValidationError, model_validator

from .agreement import krippendorff_alpha
from .schema import BenchmarkItem

FORMAT = "dariaccess-review/1"
_REVIEWER_ID = r"^[A-Za-z0-9_-]{2,32}$"

Decision = Literal["approve", "reject", "dispute", "correct"]
Flag = Literal["iranian_persian_substitution", "unnatural_wording", "cultural_inaccuracy"]

_DECISIONS: dict[Decision, str] = {
    "approve": "Approve as written",
    "correct": "Needs the correction below",
    "dispute": "Unsure, needs discussion",
    "reject": "Reject",
}
_FLAGS: dict[Flag, str] = {
    "iranian_persian_substitution": "Uses Iranian Persian where Afghan Dari is expected",
    "unnatural_wording": "Unnatural wording",
    "cultural_inaccuracy": "Culturally inaccurate",
}


class ReviewImportError(ValueError):
    """A review file is malformed, stale or lacks consent."""


class ReviewRecord(BaseModel):
    """One reviewer's judgement of one item."""

    model_config = ConfigDict(extra="forbid")

    reviewer_id: str = Field(pattern=_REVIEWER_ID)
    item_id: str
    content_hash: str
    decision: Decision
    flags: list[Flag] = Field(default_factory=list)
    correction: str = ""
    comment: str = ""

    @model_validator(mode="after")
    def _needs_text(self) -> Self:
        if self.decision == "correct" and not self.correction.strip():
            raise ValueError(f"{self.item_id}: a correction needs corrected text")
        return self


class _ReviewFile(BaseModel):
    model_config = ConfigDict(extra="forbid")

    format: Literal["dariaccess-review/1"]
    packet_id: str
    reviewer_id: str = Field(pattern=_REVIEWER_ID)
    consent: Literal[True]
    reviews: list[ReviewRecord]


class ItemReviewSummary(BaseModel):
    item_id: str
    decisions: dict[str, Decision]
    unanimous: bool
    needs_adjudication: bool
    flags: dict[str, int]


class ReviewSummary(BaseModel):
    """Agreement covers only items judged by at least two reviewers."""

    n_reviewers: int
    n_items: int
    n_multiply_reviewed: int
    unanimous_share: float | None
    krippendorff_alpha: float | None
    disputed: list[str]
    items: list[ItemReviewSummary]


def content_hash(item: BenchmarkItem) -> str:
    """Hash of everything a reviewer judges; metadata edits leave it unchanged."""
    fields = {
        "task_id", "language", "script", "prompt", "context", "options", "reference_answer",
        "acceptable_answers", "required_facts", "prohibited_inferences", "evaluation_type",
    }  # fmt: skip
    payload = json.dumps(item.model_dump(mode="json", include=fields), sort_keys=True)
    return hashlib.sha256(payload.encode()).hexdigest()


def _content(item: BenchmarkItem) -> str:
    direction = "rtl" if item.script == "Arab" else "ltr"
    attrs = f'dir="{direction}" lang="{item.language}-{item.script}"'

    def block(title: str, body: str) -> str:
        return f'<h3>{title}</h3><div class="text" {attrs}>{body}</div>'

    parts = []
    if item.context:
        parts.append(block("Document", html.escape(item.context)))
    parts.append(block("Prompt", html.escape(item.prompt)))
    if item.options:
        rows = "".join(
            f"<div>{html.escape(k)}) {html.escape(v)}</div>" for k, v in item.options.items()
        )
        parts.append(block("Options", rows))
    parts.append(block("Expected answer", html.escape(item.reference_answer)))
    if item.acceptable_answers:
        parts.append(block("Also accepted", html.escape("\n".join(item.acceptable_answers))))
    if item.required_facts:
        facts = "\n".join(" / ".join(f.any_of) for f in item.required_facts)
        parts.append(block("Facts the answer must state", html.escape(facts)))
    if item.prohibited_inferences:
        parts.append(
            block(
                "Claims the answer must not make",
                html.escape("\n".join(item.prohibited_inferences)),
            )
        )
    return "".join(parts)


def _card(number: int, item: BenchmarkItem, source: BenchmarkItem | None) -> str:
    n = f"i{number}"
    decisions = "".join(
        f'<label><input type="radio" name="{n}-decision" value="{value}"> {text}</label>'
        for value, text in _DECISIONS.items()
    )
    flags = "".join(
        f'<label><input type="checkbox" name="{n}-flag" value="{value}"> {text}</label>'
        for value, text in _FLAGS.items()
    )
    original = (
        f"<details><summary>Show the original it was translated from</summary>{_content(source)}</details>"
        if source
        else ""
    )
    return (
        f'<section class="card" data-item="{html.escape(item.item_id)}" '
        f'data-hash="{content_hash(item)}" aria-labelledby="{n}-title">'
        f'<h2 id="{n}-title">Item {number} <small>{html.escape(item.item_id)}, '
        f"{html.escape(item.domain.replace('_', ' '))}</small></h2>"
        f"{_content(item)}{original}"
        f'<fieldset><legend>Your decision</legend><div class="row">{decisions}</div></fieldset>'
        f'<fieldset><legend>Problems, if any</legend><div class="row">{flags}</div></fieldset>'
        f'<label for="{n}-fix">Corrected text</label>'
        f'<textarea id="{n}-fix" data-field="correction" dir="auto" rows="3"></textarea>'
        f'<label for="{n}-note">Comment</label>'
        f'<textarea id="{n}-note" data-field="comment" dir="auto" rows="2"></textarea></section>'
    )


_STYLE = """
:root{color-scheme:light}
*{box-sizing:border-box}
body{font:16px/1.6 system-ui,sans-serif;max-width:46rem;margin:0 auto;padding:1.5rem 1rem 7rem;color:#1c1c1c;background:#fff}
h1{font-size:1.5rem;line-height:1.3}h2{font-size:1.15rem;margin:0 0 .5rem}h3{font-size:.875rem;margin:1rem 0 .25rem;color:#444}
small{font-weight:400;font-size:.875rem;color:#555}
.notice{border:1px solid #8a6d00;background:#fff8dc;padding:.25rem 1rem;border-radius:6px}
.card{border-top:1px solid #bbb;padding:1.75rem 0}
.text{white-space:pre-wrap;overflow-wrap:anywhere;background:#f4f4f2;padding:.75rem 1rem;border-radius:6px}
.text[dir=rtl]{font:1.2rem/2 "Noto Naskh Arabic","Geeza Pro","Segoe UI",Tahoma,sans-serif;text-align:right}
fieldset{border:0;padding:0;margin:1rem 0 0}legend,label[for]{font-weight:600}label[for]{display:block;margin-top:1rem}
.row label{display:block;padding:.3rem 0}
textarea{width:100%;font:inherit;padding:.5rem;border:1px solid #767676;border-radius:4px}
:focus-visible{outline:3px solid #0b57d0;outline-offset:2px}
footer{position:fixed;inset:auto 0 0;background:#fff;border-top:1px solid #bbb;padding:.75rem 1rem;display:flex;gap:1rem;justify-content:center;align-items:center;flex-wrap:wrap}
button{font:inherit;font-weight:600;padding:.5rem 1rem;border:0;border-radius:6px;background:#0b57d0;color:#fff;cursor:pointer}
button:disabled{background:#666;cursor:not-allowed}
"""

_SCRIPT = """
const meta = JSON.parse(document.getElementById("meta").textContent);
const cards = [...document.querySelectorAll(".card")];
const consent = document.getElementById("consent");
const body = document.getElementById("items");
const button = document.getElementById("save");
const status = document.getElementById("status");
const key = "dariaccess:" + meta.packet_id;
let dirty = false;

function collect() {
  return cards.map(card => ({
    reviewer_id: meta.reviewer_id,
    item_id: card.dataset.item,
    content_hash: card.dataset.hash,
    decision: (card.querySelector("input[type=radio]:checked") || {}).value || null,
    flags: [...card.querySelectorAll("input[type=checkbox]:checked")].map(e => e.value),
    correction: card.querySelector("[data-field=correction]").value,
    comment: card.querySelector("[data-field=comment]").value,
  }));
}
function refresh() {
  body.disabled = button.disabled = !consent.checked;
  const done = collect().filter(r => r.decision).length;
  status.textContent = consent.checked
    ? done + " of " + cards.length + " items decided"
    : "Tick the consent box to begin";
}
function restore() {
  let saved = null;
  try { saved = JSON.parse(localStorage.getItem(key)); } catch (e) { return; }
  if (!saved) return;
  consent.checked = saved.consent === true;
  cards.forEach(card => {
    const r = saved.reviews.find(x => x.item_id === card.dataset.item && x.content_hash === card.dataset.hash);
    if (!r) return;
    card.querySelectorAll("input[type=radio]").forEach(e => { e.checked = e.value === r.decision; });
    card.querySelectorAll("input[type=checkbox]").forEach(e => { e.checked = r.flags.includes(e.value); });
    card.querySelector("[data-field=correction]").value = r.correction;
    card.querySelector("[data-field=comment]").value = r.comment;
  });
}
document.addEventListener("input", () => {
  dirty = true;
  try { localStorage.setItem(key, JSON.stringify({consent: consent.checked, reviews: collect()})); } catch (e) {}
  refresh();
});
window.addEventListener("beforeunload", e => { if (dirty) e.preventDefault(); });
button.addEventListener("click", () => {
  const all = collect();
  const incomplete = all.findIndex(r =>
    (r.decision === "correct" && !r.correction.trim()) ||
    (!r.decision && (r.flags.length || r.correction.trim() || r.comment.trim())));
  if (incomplete >= 0) {
    const missing = all[incomplete].decision ? "[data-field=correction]" : "input[type=radio]";
    cards[incomplete].querySelector(missing).focus();
    status.textContent = "Item " + (incomplete + 1) + " needs " +
      (all[incomplete].decision ? "the corrected text" : "a decision");
    return;
  }
  const reviews = all.filter(r => r.decision);
  if (!reviews.length) { status.textContent = "Decide at least one item first"; return; }
  const file = {format: meta.format, packet_id: meta.packet_id, reviewer_id: meta.reviewer_id, consent: true, reviews};
  const link = document.createElement("a");
  link.href = URL.createObjectURL(new Blob([JSON.stringify(file, null, 2)], {type: "application/json"}));
  link.download = "review_" + meta.reviewer_id + "_" + meta.packet_id + ".json";
  link.click();
  dirty = false;
  status.textContent = "Saved " + reviews.length + " of " + cards.length + " items. Send the file back to the project.";
});
restore();
refresh();
"""


def export_packet(
    items: Sequence[BenchmarkItem],
    path: str | Path,
    reviewer_id: str,
    seed: int,
    *,
    sources: Sequence[BenchmarkItem] = (),
) -> str:
    """Write a packet and return its id.

    ``sources`` optionally supplies original-language versions, shown on
    request beside the items translated from them.
    """
    if not re.fullmatch(_REVIEWER_ID, reviewer_id):
        raise ValueError("reviewer_id must be an anonymous code: 2-32 letters, digits, _ or -")
    if not items:
        raise ValueError("no items to review")
    if len({i.item_id for i in items}) != len(items):
        raise ValueError("duplicate items in packet")
    ordered = sorted(items, key=lambda i: i.item_id)
    random.Random(f"{seed}:{reviewer_id}").shuffle(ordered)
    originals = {s.task_id: s for s in sources if s.language == s.original_language}
    fingerprint = json.dumps([reviewer_id, seed, *[(i.item_id, content_hash(i)) for i in ordered]])
    packet_id = hashlib.sha256(fingerprint.encode()).hexdigest()[:12]
    cards = "".join(
        _card(n, item, originals.get(item.task_id) if item.derivation == "translated" else None)
        for n, item in enumerate(ordered, 1)
    )
    # "<" is escaped so that no value could ever close the script element.
    meta = json.dumps(
        {"format": FORMAT, "packet_id": packet_id, "reviewer_id": reviewer_id}
    ).replace("<", "\\u003c")
    page = f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>DariAccess review packet</title><style>{_STYLE}</style></head><body>
<h1>DariAccess review packet</h1>
<div class="notice"><p><strong>These items were drafted by an AI system and are unverified.</strong>
They may contain wrong, unnatural or culturally inaccurate language. Please judge them critically.</p></div>
<p>There are {len(ordered)} items, in random order. You can stop at any time and skip any item.
Regional differences within Afghan Dari are valid: use the comment box to say where a usage is common.</p>
<h2>Consent</h2>
<p>Taking part is voluntary. The file you save contains your reviewer code
(<strong>{html.escape(reviewer_id)}</strong>), your decisions and your comments, and nothing else about you.
Please do not write names or other personal details. The project may use your review to correct the items
and may publish it under your code. Until you save, answers stay in this browser on this device.</p>
<p><label><input type="checkbox" id="consent"> I have read this and agree to take part</label></p>
<noscript><p><strong>This form needs JavaScript to save your answers.</strong></p></noscript>
<fieldset id="items" disabled>{cards}</fieldset>
<footer><span id="status" role="status"></span><button type="button" id="save" disabled>Save my review file</button></footer>
<script type="application/json" id="meta">{meta}</script>
<script>{_SCRIPT}</script></body></html>
"""
    Path(path).write_text(page, encoding="utf-8")
    return packet_id


def import_reviews(path: str | Path, items: Sequence[BenchmarkItem]) -> list[ReviewRecord]:
    """Validate a returned review file against the current items.

    Raises ReviewImportError on any problem; nothing is imported partially and
    no item is modified.
    """
    try:
        data = _ReviewFile.model_validate_json(Path(path).read_text(encoding="utf-8"))
    except (ValidationError, UnicodeDecodeError) as exc:
        raise ReviewImportError(f"{path} is not a valid review file: {exc}") from exc
    hashes = {item.item_id: content_hash(item) for item in items}
    seen: set[str] = set()
    for review in data.reviews:
        if review.reviewer_id != data.reviewer_id:
            raise ReviewImportError(f"{review.item_id}: reviewer id differs from the file's")
        if review.item_id in seen:
            raise ReviewImportError(f"{review.item_id}: reviewed twice in one file")
        seen.add(review.item_id)
        if review.item_id not in hashes:
            raise ReviewImportError(f"{review.item_id}: unknown item")
        if review.content_hash != hashes[review.item_id]:
            raise ReviewImportError(f"{review.item_id}: the item changed after this review")
    return data.reviews


def summarize_reviews(reviews: Sequence[ReviewRecord]) -> ReviewSummary:
    """Summarize decisions; mixed decisions or any dispute need adjudication."""
    by_item: dict[str, dict[str, ReviewRecord]] = {}
    for review in reviews:
        judged = by_item.setdefault(review.item_id, {})
        if review.reviewer_id in judged:
            raise ValueError(f"{review.reviewer_id} reviewed {review.item_id} more than once")
        judged[review.reviewer_id] = review
    items = []
    for item_id, judged in sorted(by_item.items()):
        decisions = {reviewer: r.decision for reviewer, r in sorted(judged.items())}
        unanimous = len(set(decisions.values())) == 1
        items.append(
            ItemReviewSummary(
                item_id=item_id,
                decisions=decisions,
                unanimous=unanimous,
                needs_adjudication=not unanimous or "dispute" in decisions.values(),
                flags=dict(Counter(flag for r in judged.values() for flag in set(r.flags))),
            )
        )
    reviewers = sorted({r.reviewer_id for r in reviews})
    multiple = [i for i in items if len(i.decisions) > 1]
    table = [[i.decisions.get(reviewer) for i in items] for reviewer in reviewers]
    return ReviewSummary(
        n_reviewers=len(reviewers),
        n_items=len(items),
        n_multiply_reviewed=len(multiple),
        unanimous_share=sum(i.unanimous for i in multiple) / len(multiple) if multiple else None,
        krippendorff_alpha=krippendorff_alpha(table) if table else None,
        disputed=[i.item_id for i in items if i.needs_adjudication],
        items=items,
    )
