"""Append-only forecast snapshots and separate retrospective assessments."""

import json
from datetime import UTC, datetime

from .common import digest, filled, require


def encode(data):
    return (json.dumps(data, ensure_ascii=False, indent=2) + "\n").encode()


def load(book):
    records = {}
    for path in sorted((book.root / "predictions").glob("*.json")):
        try:
            require(not path.is_symlink(), "Unexpected symlink")
            raw = path.read_bytes()
            data = json.loads(raw)
            require(isinstance(data, dict), "Expected a prediction object")
            key = data["experiment"]
            require(filled(key) and book.kinds.get(key) == "E", "Unknown experiment")
            require(data["goal"] == book.meta[key]["goal"], "Prediction goal changed")
            entries = records.setdefault(key, [])
            previous = entries[-1]["digest"] if entries else None
            require(not entries or "outcome" not in entries[-1], "Outcome already recorded")
            require(data["previous"] == previous, "Prediction history is incomplete")
            require(datetime.fromisoformat(data["at"]).tzinfo, "Missing time zone")
            sha = digest(raw)
            require(path.name == f"{key}-{len(entries) + 1:06}-{sha}.json", "Edited prediction")
            if "outcome" in data:
                require(
                    entries
                    and filled(data["outcome"])
                    and book.meta[key]["status"] in ("completed", "failed", "stopped"),
                    "Outcome requires a finished experiment and forecast",
                )
                require(
                    isinstance(data["evidence"], list)
                    and (data["evidence"] or book.meta[key]["status"] != "completed"),
                    "Missing outcome evidence",
                )
                for ev in data["evidence"]:
                    require(filled(data["inputs"][ev]), "Missing evidence digest")
                    require(
                        book.kinds.get(ev) == "EV" and book.meta[ev].get("experiment") == key,
                        "Outcome evidence must belong to this experiment",
                    )
            else:
                require(isinstance(data.get("theories", {}), dict), "Invalid theory snapshot")
                require(
                    filled(data["prediction"]) and filled(data["protocol"]), "Missing prediction"
                )
            entries.append(dict(data, digest=sha))
        except (ValueError, TypeError, KeyError, OSError) as exc:
            book.errors.append(f"{path.name}: {exc}")
    return records


def summary(book):
    result = {}
    for key, entries in book.predictions.items():
        if not entries:
            continue
        last = entries[-1]
        forecast = entries[-2] if "outcome" in last else last
        result[key] = dict(
            versions=len(entries) - int("outcome" in last),
            protocol_changed=forecast["protocol"] != book.science(key)
            or any(
                theory not in book.meta or book.fingerprint(theory) != fingerprint
                for theory, fingerprint in forecast.get("theories", {}).items()
            ),
            assessed="outcome" in last,
            evidence_changed=[
                ev
                for ev in last.get("evidence", [])
                if ev in book.reviews or book.fingerprint(ev) != last["inputs"][ev]
            ],
        )
    return result


def write(book, args, key):
    require(book.kinds[key] == "E", "Expected experiment ID")
    entries = book.predictions.get(key, [])
    if args.command == "predictions":
        return {"history": entries}
    require(not entries or "outcome" not in entries[-1], "Outcome already recorded")
    m = book.meta[key]
    data = dict(
        experiment=key,
        goal=m["goal"],
        at=datetime.now(UTC).isoformat(),
        previous=entries[-1]["digest"] if entries else None,
    )
    if args.command == "predict":
        require(m["status"] == "planned", "Only planned experiments accept forecasts")
        require(
            not any(x.get("experiment") == key for x in book.meta.values()),
            "Evidence already exists",
        )
        require(filled(args.prediction), "Provide a prediction")
        data.update(prediction=args.prediction, protocol=book.science(key))
        if "expectations" in m:
            data["theories"] = {t: book.fingerprint(t) for t in m["expectations"]}
    else:
        require(
            entries and m["status"] in ("completed", "failed", "stopped"),
            "Need a forecast and a finished experiment",
        )
        require(filled(args.outcome), "Provide an assessment")
        require(args.evidence or m["status"] != "completed", "Cite evidence for this result")
        for ev in args.evidence:
            require(
                book.kinds.get(ev) == "EV" and book.meta[ev].get("experiment") == key,
                "Expected evidence from this experiment",
            )
            require(ev not in book.reviews, "Review the evidence first")
        data.update(
            outcome=args.outcome,
            evidence=args.evidence,
            inputs={ev: book.fingerprint(ev) for ev in args.evidence},
        )
    raw = encode(data)
    path = book.root / "predictions" / f"{key}-{len(entries) + 1:06}-{digest(raw)}.json"
    path.parent.mkdir(exist_ok=True)
    with path.open("xb") as out:
        out.write(raw)
    return {"record": str(path), "version": len(entries) + 1}
