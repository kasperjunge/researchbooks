"""Small, reversible edits for a single writer."""

import re
from argparse import Namespace

import yaml

from . import annotations, inquiry, predictions
from .book import FOLDERS, Book, UniqueLoader
from .common import filled, require

KINDS = ("Q", "H", "T", "E", "EV", "F")


def configure(sub, name):
    if name == "annotate":
        annotations.configure(sub)
    if name == "new":
        sub.add_argument("kind", choices=KINDS)
        sub.add_argument("title")
        sub.add_argument("--fields", default="{}", help="YAML mapping, including typed links")
        sub.add_argument("--body", required=True)
    if name == "reflect":
        for field in ("progress", "priority", "alternative", "revisit"):
            sub.add_argument("--" + field, required=True)
        sub.add_argument("--finding", action="append", default=[])
    if name == "finish":
        sub.add_argument("target")
        sub.add_argument("--outcome", help="Required for a forecasted experiment")


def checked(root):
    book = Book(root)
    require(not book.errors, "\n".join(book.errors))
    return book


def create(book, args):
    require(book.active, "An approved goal is required")
    goal = book.active
    if args.command == "annotate":
        kind = "A"
        fields = annotations.fields(book, args)
        goal = book.meta[args.target]["goal"]
        title = f"Retrospective annotation for {args.target}"
        body = args.reason
    elif args.command == "reflect":
        kind = "R"
        title = "Strategy review"
        fields = {k: getattr(args, k) for k in ("progress", "priority", "alternative", "revisit")}
        fields.update(considered=inquiry.finished(book), findings=args.finding)
        body = args.progress
    else:
        kind = args.kind
        title = args.title
        body = args.body
        fields = yaml.load(args.fields, Loader=UniqueLoader)
        require(
            isinstance(fields, dict) and all(filled(k) for k in fields), "Expected named fields"
        )
        require(not {"goal", "id"} & fields.keys(), "ID and goal are assigned automatically")
        require(
            filled(title) and len(title.splitlines()) == 1 and filled(body),
            "Provide title and body",
        )
        # Infer navigation links only. The researcher supplies all scientific judgments.
        if kind == "F" and "questions" not in fields and isinstance(fields.get("evidence"), list):
            sources = [
                book.meta.get(ev, {}).get("experiment") for ev in fields["evidence"] if filled(ev)
            ]
            if sources and all(sources):
                fields["questions"] = sorted(
                    {q for e in sources for q in book.meta[e]["questions"]}
                )
        if kind == "E" and filled(fields.get("replicates")):
            original = fields["replicates"]
            if book.kinds.get(original) == "E":
                fields.setdefault("questions", book.meta[original]["questions"])
        defaults = {"Q": "open", "T": "working", "E": "planned", "F": "inconclusive"}
        if kind in defaults:
            fields.setdefault("status", defaults[kind])
    number = max((int(k[len(kind) :]) for k, v in book.kinds.items() if v == kind), default=0) + 1
    key = f"{kind}{number:03}"
    path = book.root / FOLDERS[kind] / (key + ".md")
    data = {"id": key, "goal": goal, **fields}
    raw = (
        "---\n"
        + yaml.safe_dump(data, sort_keys=False, allow_unicode=True)
        + f"---\n# {title}\n\n{body}\n"
    )
    path.parent.mkdir(exist_ok=True)
    with path.open("x") as stream:
        try:
            stream.write(raw)
            stream.flush()
            updated = checked(book.root)
        except Exception:
            path.unlink()
            raise
    return dict(created=key, path=str(path), review=updated.reviews.get(key))


def finish(book, args, replace):
    key = args.target
    require(
        book.kinds.get(key) == "E" and book.meta[key]["status"] == "running",
        "Expected running experiment",
    )
    evidence = sorted(
        k for k, m in book.meta.items() if book.kinds[k] == "EV" and m.get("experiment") == key
    )
    require(evidence, "Record evidence before finishing")
    require(
        not any(k in book.reviews for k in [key, *evidence]), "Review inputs and evidence first"
    )
    forecast = predictions.summary(book).get(key)
    if forecast:
        require(not forecast["protocol_changed"], "Protocol changed. Assess deviations manually.")
        require(filled(args.outcome), "Provide --outcome for this prediction")
    else:
        require(args.outcome is None, "No forecast. Describe retrospective results in evidence.")
    path = book.root / book.paths[key]
    original = book.raw[key]
    # Preserve comments, ordering, formatting and protocol text.
    raw, n = re.subn(
        rb"(?m)^(status:[ \t]*)running(?=[ \t]*(?:#.*)?\r?$)", rb"\g<1>completed", original, count=1
    )
    require(n and book.raw[key] == path.read_bytes(), "Expected unchanged plain status: running")
    replace(path, raw)
    result = dict(completed=key, evidence=evidence)
    try:
        updated = checked(book.root)
        require(
            updated.meta[key]["status"] == "completed"
            and updated.science(key) == book.science(key),
            "Edit status manually for this YAML layout",
        )
        if forecast:
            result.update(
                predictions.write(
                    updated,
                    Namespace(command="outcome", outcome=args.outcome, evidence=evidence),
                    key,
                )
            )
    except Exception:
        replace(path, original)
        raise
    return result
