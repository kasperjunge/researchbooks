"""Field-wide knowledge can outlive a goal and inform its first draft."""

import re
from datetime import date

from .common import filled, require

OBJECTIVE = "Understand the field, challenge its assumptions and identify ideas worth combining."
TEMPLATE = f"""---
objective: {OBJECTIVE}
next_search: Identify the closest prior work and a credible competing explanation.
searches: []
---
# Understanding the field

## Current best results and conditions

## Competing explanations and disagreements

## Open questions and opportunities for synthesis

## Implications for our goal
"""


def initialize(root):
    for folder in ("literature", "concepts"):
        (root / folder).mkdir(exist_ok=True)
    path = root / "field.md"
    if not path.exists():
        with path.open("x") as stream:
            stream.write(TEMPLATE)


def validate(book, key):
    m = book.meta[key]
    kind = book.kinds[key]
    if key == "field.md":
        require(filled(m.get("objective")), "Missing standing objective")
        require(filled(m.get("next_search")), "Describe the next search")
        searches = m.get("searches", [])
        require(isinstance(searches, list), "searches must be a list")
        for search in searches:
            require(
                isinstance(search, dict)
                and all(filled(search.get(f)) for f in ("where", "query", "limits")),
                "Each search needs where, query and limits",
            )
            try:
                search["date"] = date.fromisoformat(str(search.get("date"))).isoformat()
            except ValueError as exc:
                raise ValueError("Search date must be YYYY-MM-DD") from exc
            sources = search.get("sources", [])
            require(isinstance(sources, list), "Search sources must be a list")
            for source in sources:
                book.connect(key, source, "L")
    if kind == "L":
        for field in ("citation", "source"):
            require(filled(m.get(field)), f"Missing {field}")
        if m.get("status") != "queued":
            for field in ("claims", "assessment"):
                require(filled(m.get(field)), f"Missing {field} for examined source")
    if kind == "C":
        require(filled(m.get("definition")), "Missing concept definition")
    if kind == "F" and "contribution" in m:
        require(
            m["contribution"]
            in (
                "known",
                "replication",
                "extension",
                "challenge",
                "synthesis",
                "potentially_original",
                "uncertain",
            ),
            "Invalid contribution",
        )
        if m["contribution"] != "uncertain":
            require(
                m.get("literature") and filled(m.get("comparison")),
                "Provide literature and comparison for a contribution judgment",
            )


def summary(book, detail=False):
    m = book.meta.get("field.md", {})
    searches = m.get("searches", [])
    dates = (
        [str(s.get("date")) for s in searches if isinstance(s, dict)]
        if isinstance(searches, list)
        else []
    )
    sources = sorted(k for k, v in book.kinds.items() if v == "L")
    concepts = sorted(k for k, v in book.kinds.items() if v == "C")
    cited = set().union(*book.inputs.values())
    result = dict(
        initialized="field.md" in book.meta,
        objective=m.get("objective", OBJECTIVE),
        last_search=max(dates, default=None),
        next_search=m.get("next_search"),
        sources=len(sources),
        concepts=len(concepts),
        queued=[k for k in sources if book.meta[k].get("status") == "queued"],
        uncited=[k for k in sources if k not in cited and book.meta[k].get("status") != "queued"],
        disputed=[k for k in concepts if book.meta[k].get("status") == "disputed"],
    )
    if detail:
        result.update(
            map=book.body.get("field.md"),
            searches=searches,
            records={
                k: dict(
                    book.meta[k],
                    title=re.search(r"^# +(.+)", book.body[k], re.M)[1],
                    review=book.reviews.get(k),
                    path=book.paths[k],
                )
                for k in sources + concepts
            },
            contributions={
                k: {name: v.get(name) for name in ("contribution", "comparison", "literature")}
                for k, v in book.meta.items()
                if book.kinds[k] == "F" and "contribution" in v
            },
        )
    return result
