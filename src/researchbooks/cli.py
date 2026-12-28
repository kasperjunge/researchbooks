"""Local command interface. Maintain a research book."""

import argparse
import json
import sys
from datetime import UTC, datetime
from pathlib import Path
from tempfile import NamedTemporaryFile

import yaml

from . import field, inquiry, predictions, sessions, workflow
from .book import EMPTY, FOLDERS, Book
from .common import filled, require


def replace(path, raw):
    path.parent.mkdir(exist_ok=True)
    with NamedTemporaryFile(dir=path.parent, delete=False) as out:
        out.write(raw)
    Path(out.name).replace(path)


def init(root):
    root.mkdir(parents=True, exist_ok=False)
    for folder in (*FOLDERS.values(), "reviews", "decisions", "chapters"):
        (root / folder).mkdir()
    field.initialize(root)
    (root / "goal.md").write_bytes(EMPTY)
    (root / "understanding.md").write_text("# Current understanding\n")
    (root / "agenda.md").write_text(
        "# Agenda\n\n## Next action\n\n## Running work\n\n## Remaining resources\n"
    )
    (root / "goals/G001.md").write_text("""---
id: G001
parent: null
---
# Research goal

## Ambition

## Question and success criteria

## Assumptions

## Resources and decision rights

## Stopping conditions
""")
    return {
        "created": str(root),
        "next": "Complete goals/G001.md together. Show the researcher "
        "the full proposal after reviewing prior work in field.md.",
    }


def decide(book, args):
    key = args.target
    require(key in book.pending, "Expected a pending goal ID")
    require(book.pending[key] == args.sha256, "Proposal changed since review")
    for value in (args.reviewer, args.source, args.statement):
        require(filled(value), "Provide reviewer, source and the actual human decision")
    if args.outcome == "approved":
        require(book.meta[key]["parent"] == book.active, "Proposal no longer extends active goal")
        require(
            any(line.strip() and not line.startswith("#") for line in book.body[key].splitlines()),
            "Complete the goal template before approval",
        )
    decision = dict(
        goal=key,
        sha256=args.sha256,
        reviewer=args.reviewer,
        timestamp=datetime.now(UTC).isoformat(),
        outcome=args.outcome,
        source=args.source,
        statement=args.statement,
        rationale=args.rationale,
    )
    path = book.root / "decisions" / f"{key}.md"
    path.parent.mkdir(exist_ok=True)
    with path.open("x") as out:
        out.write("---\n" + yaml.safe_dump(decision, sort_keys=False, allow_unicode=True) + "---\n")
    if args.outcome == "approved":
        replace(book.root / "goal.md", book.raw[key])
    return {"goal": key, "recorded": args.outcome}


def execute(args):
    root = args.book
    if args.command == "init":
        return init(root), 0
    book = Book(root)
    if args.command == "field":
        require(not book.errors, "\n".join(book.errors))
        if args.init:
            field.initialize(root)
            book = Book(root)
        return field.summary(book, detail=True), 0
    if args.command == "status":
        return book.status(), int(bool(book.errors))
    if args.command == "check":
        return dict(valid=not book.errors, errors=book.errors, reviews=book.reviews), int(
            bool(book.errors)
        )
    if args.command == "session" and args.action in ("stop", "update") and book.missing:
        # A lost output should not prevent accounting for work or closing the window.
        require(book.errors == book.missing, "\n".join(book.errors))
        return sessions.update(book, args, replace), 0
    require(not book.errors, "\n".join(book.errors))
    if args.command == "inquiry":
        return inquiry.summary(book, detail=True), 0
    if args.command in ("new", "reflect", "annotate"):
        return workflow.create(book, args), 0
    if args.command == "finish":
        return workflow.finish(book, args, replace), 0
    if args.command == "upgrade-receipts":
        for key, data in book.upgrades.items():
            replace(book.receipt(key), (json.dumps(data, indent=2) + "\n").encode())
        return {"upgraded": sorted(book.upgrades), "reviews": book.reviews}, 0
    if args.command == "session":
        return sessions.update(book, args, replace), 0
    if args.command == "decide":
        return decide(book, args), 0
    key = args.target
    if args.command == "impact" and key in book.file_hashes:
        return {"affected": book.impact(key)}, 0
    if key not in book.meta:
        key = next((k for k, v in book.paths.items() if v == key), key)
    require(key in book.meta, f"Unknown record or document: {key}")
    if args.command in ("predict", "predictions", "outcome"):
        return predictions.write(book, args, key), 0
    if args.command == "impact":
        return {"affected": book.impact(key)}, 0
    if args.command == "related":
        return {"related": sorted(book.related[key])}, 0
    require(filled(args.reason), "A review needs a reason")
    require(key in book.reviews, "No outstanding review")
    waiting = book.reviews[key]["waiting_for"]
    require(not waiting, "Review first: " + ", ".join(waiting))
    data = dict(path=book.paths[key], inputs=book.snapshot(key), reason=args.reason)
    replace(book.receipt(key), (json.dumps(data, indent=2) + "\n").encode())
    return {"reviewed": key}, 0


def parser():
    cli = argparse.ArgumentParser(prog="researchbooks", description=__doc__)
    cli.add_argument("--book", type=Path, default=Path("researchbook"), help="book directory")
    commands = cli.add_subparsers(dest="command", required=True)
    for name, description in {
        "annotate": "Record a later interpretation without editing the original experiment",
        "inquiry": "Inspect strategy, competing predictions, replications and evidence maturity",
        "reflect": "Record progress and reconsider priorities without revising the goal",
        "new": "Create a validated record with the next ID and active goal",
        "finish": "Complete a running experiment with its reviewed evidence and assessment",
        "upgrade-receipts": "Convert matching legacy input hashes without accepting new inputs",
        "field": "Show field objective, search coverage, disagreements and next search",
        "session": "Start, track or close a research window",
        "predict": "Save a versioned prediction and protocol before running",
        "predictions": "Show forecast history and outcome",
        "outcome": "Assess a finished experiment against its forecast",
        "init": "Create a new book",
        "status": "Show decisions, reviews, work and agenda",
        "check": "Validate the book without refreshing reviews",
        "related": "List direct links in both directions",
        "impact": "List all downstream dependents",
        "review": "Record a judgment on current inputs",
        "decide": "Record an explicit human decision on an exact proposal",
    }.items():
        sub = commands.add_parser(name, help=description)
        if name == "session":
            sessions.configure(sub)
            continue
        sub.add_argument("--json", action="store_true")
        workflow.configure(sub, name)
        if name == "field":
            sub.add_argument(
                "--init", action="store_true", help="Add field files to an existing book"
            )
        if name in ("predict", "predictions", "outcome"):
            sub.add_argument("target")
        if name == "predict":
            sub.add_argument("prediction")
        if name == "outcome":
            sub.add_argument("outcome")
            sub.add_argument("--evidence", action="append", default=[])
        if name in ("related", "impact", "review", "decide"):
            sub.add_argument("target", help="record ID or book-relative path")
        if name == "review":
            sub.add_argument("--reason", required=True)
        if name == "decide":
            sub.add_argument("outcome", choices=("approved", "rejected", "amended"))
            for option in ("sha256", "reviewer", "source", "statement"):
                sub.add_argument("--" + option, required=True)
            sub.add_argument("--rationale")
    return cli


def main():
    args = parser().parse_args()
    try:
        result, code = execute(args)
    except (ValueError, OverflowError, OSError, yaml.YAMLError) as exc:
        result, code = {"error": str(exc)}, 1
    if args.json:
        print(json.dumps(result, indent=2, ensure_ascii=False, default=str))
    else:
        for label, value in result.items():
            if isinstance(value, (list, dict)):
                value = (
                    json.dumps(value, indent=2, ensure_ascii=False, default=str)
                    if value
                    else "none"
                )
            print(
                f"{label.capitalize()}: {value if value is not None else 'none'}",
                file=sys.stderr if label == "error" else sys.stdout,
            )
    return code
