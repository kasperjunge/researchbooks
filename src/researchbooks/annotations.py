"""Dated interpretations of completed work, kept outside experiment protocols."""

from datetime import UTC, datetime
from graphlib import CycleError, TopologicalSorter

from .common import filled, require


def configure(sub):
    sub.add_argument("target", help="Completed experiment ID")
    sub.add_argument("--reason", required=True, help="Basis for the later interpretation")
    sub.add_argument("--replicates", help="Completed original experiment ID")
    sub.add_argument("--changed")
    sub.add_argument("--held-fixed")
    sub.add_argument(
        "--theory",
        nargs=2,
        metavar=("ID", "INTERPRETATION"),
        action="append",
        default=[],
        help="Repeat to compare theories retrospectively",
    )
    sub.add_argument("--evidence", action="append", default=[])


def fields(book, args):
    require(book.kinds.get(args.target) == "E", "Expected an experiment ID")
    require(filled(args.reason), "Explain the basis for this annotation")
    data = dict(target=args.target, recorded_at=datetime.now(UTC).isoformat())
    if args.replicates is not None:
        data.update(replicates=args.replicates, changed=args.changed, held_fixed=args.held_fixed)
    else:
        require(args.changed is None and args.held_fixed is None, "Specify --replicates first")
    if args.theory:
        require(len(dict(args.theory)) == len(args.theory), "Duplicate theory")
        data["interpretations"] = dict(args.theory)
    if args.evidence:
        data["evidence"] = args.evidence
    return data


def validate(book, key):
    m = book.meta[key]
    target = m.get("target")
    book.connect(key, target, "E", True)
    require(book.meta[target]["status"] == "completed", "Annotate completed experiments only")
    require(m["goal"] == book.meta[target]["goal"], "Use the target experiment's goal")
    require(
        filled(m.get("recorded_at")) and datetime.fromisoformat(m["recorded_at"]).tzinfo,
        "Expected recorded_at with a time zone",
    )
    require(filled(book.body[key].partition("\n")[2]), "Explain the annotation")
    require("expectations" not in m, "Use interpretations for retrospective theory links")
    interpretations = m.get("interpretations", {})
    require(isinstance(interpretations, dict), "Expected theory interpretations")
    require(interpretations or "replicates" in m, "Provide a replication or theory interpretation")
    for theory, text in interpretations.items():
        book.connect(key, theory, "T", True)
        require(filled(text), "Missing theory interpretation")
    if "replicates" in m:
        original = m["replicates"]
        book.connect(key, original, "E", True)
        require(
            original != target and book.meta[original]["status"] == "completed",
            "Expected a different completed original",
        )
        for field in ("changed", "held_fixed"):
            require(filled(m.get(field)), f"Missing {field}")
    else:
        require("changed" not in m and "held_fixed" not in m, "Missing replication link")


def check_links(book):
    # Annotations depend on both experiments. Check the separate historical
    # lineage too, including links recorded directly in original protocols.
    parents = {}
    for key, m in book.meta.items():
        if book.kinds[key] not in ("A", "E") or "replicates" not in m:
            continue
        target = m["target"] if book.kinds[key] == "A" else key
        parent = m["replicates"]
        if parents.setdefault(target, parent) != parent:
            book.errors.append(f"{target}: conflicting replication originals")
    try:
        TopologicalSorter({k: [v] for k, v in parents.items()}).prepare()
    except CycleError:
        book.errors.append("Replication cycle")


def records(book):
    return {
        k: dict(record=m, body=book.body[k], review=book.reviews.get(k))
        for k, m in book.meta.items()
        if book.kinds[k] == "A"
    }
