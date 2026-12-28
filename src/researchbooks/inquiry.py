"""Research strategy, competing explanations and evidence provenance."""

import re
from collections import Counter

from . import annotations, predictions
from .common import filled, require

INTERVAL = 3
FINISHED = ("completed", "failed", "stopped")


def validate(book, key):
    kind = book.kinds[key]
    m = book.meta[key]
    if kind == "T":
        for name in ("assumptions", "explains", "falsifier"):
            require(filled(m.get(name)), f"Missing {name}")
    if kind == "R":
        for name in ("progress", "priority", "alternative", "revisit"):
            require(filled(m.get(name)), f"Missing {name}")
        seen = m.get("considered")
        require(isinstance(seen, list), "Expected considered experiment list")
        for exp in seen:
            book.connect(key, exp, "E", True)
            require(
                book.meta[exp].get("goal") == m["goal"]
                and book.meta[exp].get("status") in FINISHED,
                "Expected finished work for this goal",
            )
    if kind == "E" and "expectations" in m:
        tests = m["expectations"]
        require(isinstance(tests, dict) and len(tests) >= 2, "Compare at least two theories")
        for theory, expected in tests.items():
            book.connect(key, theory, "T", True)
            require(filled(expected), "Missing theory prediction")
        require(len(set(tests.values())) > 1, "Describe different predictions")
    if kind == "E" and "replicates" in m:
        original = m["replicates"]
        book.connect(key, original, "E", True)
        require(book.meta[original].get("status") == "completed", "Replicate completed work")
        for name in ("changed", "held_fixed"):
            require(filled(m.get(name)), f"Missing {name}")
    if kind == "F":
        for name in ("supports", "challenges"):
            values = m.get(name, [])
            require(isinstance(values, list), f"{name} must be a list")
            for theory in values:
                book.connect(key, theory, "T", True)
        require(
            not set(m.get("supports", [])) & set(m.get("challenges", [])),
            "Cannot both support and challenge the same theory in one finding",
        )
        if "maturity" in m:
            require(
                m["maturity"]
                in (
                    "exploratory",
                    "retrospective",
                    "prospective",
                    "replicated",
                    "generalized",
                    "mechanism",
                ),
                "Unknown maturity",
            )
            for name in ("scope", "limitations", "justification"):
                require(filled(m.get(name)), f"Missing {name}")


def experiments(book, finding):
    return sorted(
        {
            book.meta[ev]["experiment"]
            for ev in book.meta[finding]["evidence"]
            if "experiment" in book.meta[ev]
        }
    )


def check_maturity(book):
    for key, m in book.meta.items():
        if book.kinds[key] != "F" or "maturity" not in m:
            continue
        exps = experiments(book, key)
        if (
            m["maturity"] == "replicated"
            and not any(
                book.meta[a]["target"] in exps and book.meta[a].get("replicates") in exps
                for a in m.get("annotations", [])
            )
            and not any(
                book.meta[e].get("replicates") in exps and book.meta[e]["status"] == "completed"
                for e in exps
            )
        ):
            book.errors.append(f"{key}: cite evidence from original and completed replication")
        if m["maturity"] == "prospective" and not any(
            "outcome" in entry and set(entry["evidence"]).intersection(m["evidence"])
            for e in exps
            for entry in book.predictions.get(e, [])
        ):
            book.errors.append(f"{key}: cite an assessed forecast's evidence")


def finished(book):
    return sorted(
        k
        for k, m in book.meta.items()
        if book.kinds[k] == "E" and m["goal"] == book.active and m["status"] in FINISHED
    )


def strategy(book):
    records = sorted(
        (k for k, m in book.meta.items() if book.kinds[k] == "R" and m["goal"] == book.active),
        key=lambda k: int(k[1:]),
    )
    last = records[-1] if records else None
    review = book.meta.get(last, {})
    new = sorted(set(finished(book)) - set(review.get("considered", [])))
    counts = Counter(q for e in new for q in book.meta[e]["questions"])
    return dict(
        goal=book.active,
        latest=last,
        priority=review.get("priority"),
        alternative=review.get("alternative"),
        progress=review.get("progress"),
        review=book.reviews.get(last),
        open_questions=[
            k
            for k, m in book.meta.items()
            if book.kinds[k] == "Q" and m["goal"] == book.active and m["status"] == "open"
        ],
        revisit=review.get("revisit"),
        since=new,
        questions=dict(counts),
        due=bool(book.active and (not last or last in book.reviews or len(new) >= INTERVAL)),
    )


def summary(book, detail=False):
    forecasts = predictions.summary(book)
    theories = {}
    findings = {}
    tests = {}
    queue = dict(
        review_first=sorted(k for k, v in book.reviews.items() if not v["waiting_for"]),
        missing_evidence=[],
        assess=[],
        drift=[],
        unclassified=[],
    )
    observed = {m.get("experiment") for k, m in book.meta.items() if book.kinds[k] == "EV"}
    for key, m in book.meta.items():
        kind = book.kinds[key]
        if kind == "T":
            theories[key] = dict(
                title=re.search(r"^# +(.+)", book.body[key], re.M)[1],
                record=m,
                review=book.reviews.get(key),
                tests=[],
                supports=[],
                challenges=[],
            )
        if kind == "E":
            if m["status"] == "completed" and key not in observed:
                queue["missing_evidence"].append(key)
            forecast = forecasts.get(key, {})
            if forecast.get("protocol_changed") or forecast.get("evidence_changed"):
                queue["drift"].append(key)
            if forecast and not forecast["assessed"] and m["status"] in FINISHED:
                queue["assess"].append(key)
            if "expectations" in m or "replicates" in m:
                tests[key] = dict(
                    status=m["status"],
                    expectations=m.get("expectations", {}),
                    replicates=m.get("replicates"),
                    changed=m.get("changed"),
                    held_fixed=m.get("held_fixed"),
                    forecast=forecast,
                    review=book.reviews.get(key),
                )
        if kind == "F":
            if "maturity" not in m:
                queue["unclassified"].append(key)
            findings[key] = dict(
                record=m, experiments=experiments(book, key), review=book.reviews.get(key)
            )
    notes = annotations.records(book)
    for aid, note in notes.items():
        target = note["record"]["target"]
        if target not in tests:
            tests[target] = dict(
                status=book.meta[target]["status"],
                expectations={},
                replicates=None,
                forecast=forecasts.get(target, {}),
                review=book.reviews.get(target),
            )
        tests[target].setdefault("retrospective_annotations", []).append(aid)
        if not note["review"] and "replicates" in note["record"]:
            tests[target]["retrospective_replication_of"] = note["record"]["replicates"]
    for k, t in theories.items():
        t["retrospective_annotations"] = [
            aid
            for aid, note in notes.items()
            if k in note["record"].get("interpretations", {}) and not note["review"]
        ]
        t["retrospective_tests"] = sorted(
            {notes[aid]["record"]["target"] for aid in t["retrospective_annotations"]}
        )
        t["tests"] = [e for e, test in tests.items() if k in test["expectations"]]
        for side in ("supports", "challenges"):
            t[side] = [
                f
                for f, v in findings.items()
                if k in v["record"].get(side, [])
                and v["record"]["status"] == "supported"
                and not v["review"]
            ]
    result = dict(
        strategy=strategy(book),
        annotation_count=len(notes),
        queue=queue,
        maturity=dict(
            Counter(v["record"].get("maturity", "unclassified") for v in findings.values())
        ),
    )
    if detail:
        result.update(
            annotations=notes,
            theories=theories,
            tests=tests,
            findings=findings,
            reflections={k: m for k, m in book.meta.items() if book.kinds[k] == "R"},
        )
    return result
