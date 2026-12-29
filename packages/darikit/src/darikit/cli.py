"""Command-line interface."""

from __future__ import annotations

import json
import sys
from dataclasses import is_dataclass
from pathlib import Path
from typing import Annotated, Any

import typer
from pydantic import BaseModel

import darikit
from darikit.errors import DariKitError

app = typer.Typer(no_args_is_help=True, help="Afghan Dari text processing.")

Text = Annotated[str, typer.Argument(help="Text to process, or - to read standard input.")]
Json = Annotated[bool, typer.Option("--json", help="Print structured JSON.")]


def _read(text: str) -> str:
    return sys.stdin.read() if text == "-" else text


def _plain(value: Any) -> Any:
    if isinstance(value, BaseModel):
        return value.model_dump(mode="json")
    if is_dataclass(value) and not isinstance(value, type):
        return {k: _plain(getattr(value, k)) for k in value.__dataclass_fields__}
    if isinstance(value, (list, tuple)):
        return [_plain(v) for v in value]
    return value


def _print_json(value: Any) -> None:
    typer.echo(json.dumps(_plain(value), ensure_ascii=False, indent=2))


def _fail(message: str) -> typer.Exit:
    typer.echo(f"Error: {message}", err=True)
    return typer.Exit(2)


@app.command()
def normalize(
    text: Text,
    aggressive: Annotated[bool, typer.Option(help="Also unify digits, marks, elongation.")] = False,
    as_json: Json = False,
) -> None:
    """Repair encoding variation without changing vocabulary."""
    result = darikit.normalize(
        _read(text), "aggressive" if aggressive else "conservative", return_metadata=True
    )
    if as_json:
        _print_json(result)
        return
    typer.echo(result.text)
    for t in result.transformations:
        typer.echo(f"  {t.rule}: {t.count} ({t.description})", err=True)


@app.command()
def tokenize(
    text: Text,
    split_compounds: Annotated[bool, typer.Option(help="Split at zero-width joiners.")] = False,
    as_json: Json = False,
) -> None:
    """Print one token per line with its kind and source offsets."""
    tokens = darikit.tokenize(_read(text), compounds="split" if split_compounds else "keep")
    if as_json:
        _print_json(tokens)
        return
    for t in tokens:
        typer.echo(f"{t.start}\t{t.end}\t{t.kind.value}\t{t.text}")


def _show_entry(e: darikit.LexiconEntry) -> None:
    typer.echo(f"{e.lemma}  [{e.id}]  {e.part_of_speech}, {e.domain}")
    typer.echo(f"  English: {', '.join(e.english_glosses)}")
    if e.iranian_persian_equivalents:
        typer.echo(f"  Iranian Persian: {'، '.join(e.iranian_persian_equivalents)}")
    if e.romanizations:
        typer.echo(f"  Romanized: {', '.join(e.romanizations)}")
    if e.notes:
        typer.echo(f"  Note: {e.notes}")
    typer.echo(f"  Status: {e.validation_status.value}")


@app.command()
def lookup(
    word: Annotated[str, typer.Argument(help="A Dari word.")],
    fuzzy: Annotated[bool, typer.Option(help="Fall back to similar spellings.")] = False,
    as_json: Json = False,
) -> None:
    """Look up a Dari word. Exits 1 when it is not recorded."""
    matches = darikit.lookup(word, fuzzy=fuzzy)
    if as_json:
        _print_json(matches)
    for m in matches if not as_json else []:
        if m.similarity is not None:
            typer.echo(f"Similar spelling ({m.similarity:.2f}):")
        _show_entry(m.entry)
    if not matches:
        hint = "" if fuzzy else " Try --fuzzy."
        typer.echo(f"{word!r} is not in the lexicon.{hint}", err=True)
        raise typer.Exit(1)


@app.command()
def explain(text: Text, as_json: Json = False) -> None:
    """Explain recorded expressions and words. Exits 1 when nothing is recorded."""
    result = darikit.explain(_read(text))
    if as_json:
        _print_json(result)
    else:
        for x in result.expressions:
            typer.echo(f"{x.expression}  [{x.id}]  {x.kind}")
            typer.echo(f"  Literal: {x.literal_meaning}")
            typer.echo(f"  Intended: {x.intended_meaning}")
            typer.echo(f"  Context: {x.context}")
            typer.echo(f"  Status: {x.validation_status.value}")
        for e in result.terms:
            _show_entry(e)
    if not result.found:
        typer.echo("Nothing recorded for this text.", err=True)
        raise typer.Exit(1)


@app.command()
def transliterate(
    text: Text,
    candidates: Annotated[int, typer.Option(help="Candidates per word.")] = 5,
    as_json: Json = False,
) -> None:
    """List candidate transliterations for each word."""
    try:
        result = darikit.transliterate(_read(text), max_candidates=candidates)
    except DariKitError as exc:
        raise _fail(str(exc)) from exc
    if as_json:
        _print_json(result)
        return
    for word in result.words:
        shown = "  ".join(f"{c.text} ({c.method})" for c in word.candidates)
        typer.echo(f"{word.source}\t{shown}")
    for warning in result.warnings:
        typer.echo(f"Note: {warning}", err=True)


@app.command()
def detect(text: Text, as_json: Json = False) -> None:
    """Report lexical evidence for Dari or Iranian Persian."""
    result = darikit.detect_variety(_read(text))
    if as_json:
        _print_json(result)
        return
    typer.echo(result.classification)
    for e in result.evidence:
        typer.echo(f"  {e.variety}: {e.text} [{e.entry_id}, {e.validation_status}]")


@app.command("validate-lexicon")
def validate_lexicon(
    entries: Annotated[Path | None, typer.Argument(help="JSONL file; default: packaged.")] = None,
) -> None:
    """Check schema, unique ids and duplicate senses."""
    try:
        lexicon = darikit.Lexicon.from_files(entries) if entries else darikit.default_lexicon()
    except (DariKitError, OSError) as exc:
        raise _fail(str(exc)) from exc
    unreviewed = sum(not e.reviewers for e in lexicon.entries)
    corroborated = sum(bool(e.corroboration) for e in lexicon.entries)
    typer.echo(
        f"OK: {len(lexicon.entries)} entries, {len(lexicon.expressions)} expressions. "
        f"{unreviewed} entries have no human review; {corroborated} also appear in a public list."
    )
