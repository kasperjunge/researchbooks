"""One ledger per authorized window. Usage and reservations are absolute amounts."""

import json
import math
import re
from datetime import UTC, datetime, timedelta

from .common import filled, require


def now():
    return datetime.now(UTC)


def amounts(values):
    result = {}
    for entry in values:
        key, sep, value = entry.partition("=")
        require(
            sep and re.fullmatch(r"[a-zA-Z][\w-]*", key) and key not in result,
            f"Expected unique resource=amount, got {entry}",
        )
        result[key] = float(value)
    validate_amounts(result)
    return result


def validate_amounts(data):
    require(
        isinstance(data, dict)
        and all(type(v) in (float, int) and math.isfinite(v) and v >= 0 for v in data.values()),
        "Resource amounts must be finite and nonnegative",
    )


def describe(data, book):
    start = datetime.fromisoformat(data["started"])
    end = datetime.fromisoformat(data["deadline"])
    stopped = data.get("stopped")
    at = datetime.fromisoformat(stopped) if stopped else now()
    require(start.tzinfo and end.tzinfo and at.tzinfo and end > start, "Invalid session times")
    require(
        data["goal"] in book.approved and filled(data["authority"]) and filled(data["stop_if"]),
        "Invalid session goal or authority",
    )
    if stopped:
        require(at >= start and filled(data["reason"]), "Invalid session stop")
        if at < end:
            require(filled(data["alternatives"]), "Early stop needs alternatives considered")
    require(isinstance(data.get("log"), list), "Missing session log")
    require("stopped" not in data or filled(stopped), "Invalid stop timestamp")
    for field in ("limits", "used", "reserved"):
        validate_amounts(data[field])
    require(
        data["limits"].keys() == data["used"].keys() == data["reserved"].keys(),
        "Inconsistent session resources",
    )
    remaining = {
        k: round(v - data["used"][k] - data["reserved"][k], 10) for k, v in data["limits"].items()
    }
    seconds = math.ceil((end - at).total_seconds())
    blockers = []
    if not stopped:
        if data["goal"] != book.active:
            blockers.append("Session goal changed. Reconcile authority before proceeding.")
        if seconds <= 0:
            blockers.append("Session deadline reached. Stop jobs and record the handoff.")
        for k, v in remaining.items():
            if v <= 0:
                blockers.append(f"No uncommitted {k} remaining")
    return dict(
        data,
        remaining=remaining,
        elapsed_seconds=int((at - start).total_seconds()),
        seconds_left=max(0, seconds),
        blockers=blockers,
        state="closed" if stopped else "expired" if seconds <= 0 else "active",
    )


def load(book):
    history = []
    for path in sorted((book.root / "sessions").glob("*.json")):
        try:
            require(not path.is_symlink(), "Unexpected symlink")
            data = json.loads(path.read_text())
            require(
                isinstance(data, dict)
                and re.fullmatch(r"S[0-9]+", path.stem)
                and data.get("id") == path.stem,
                "Invalid session ID",
            )
            history.append(describe(data, book))
        except (ValueError, TypeError, KeyError, OSError, OverflowError) as exc:
            book.errors.append(f"{path.name}: {exc}")
    active = [s for s in history if s["state"] != "closed"]
    if len(active) > 1:
        book.errors.append("Multiple open sessions")
    return history, active[0] if active else None


def update(book, args, replace):
    current = book.session
    if args.action == "history":
        return {"sessions": book.history}
    if args.action == "start":
        require(not current, "Close the previous session first")
        require(
            book.active and filled(args.authority) and filled(args.stop_if),
            "Need an approved goal, authority and stop conditions",
        )
        require(args.minutes > 0, "Provide a positive duration")
        start = now()
        limits = amounts(args.limit)
        zeros = dict.fromkeys(limits, 0)
        number = max((int(s["id"][1:]) for s in book.history), default=0) + 1
        data = dict(
            id=f"S{number:03}",
            goal=book.active,
            authority=args.authority,
            started=start.isoformat(),
            deadline=(start + timedelta(minutes=args.minutes)).isoformat(),
            stop_if=args.stop_if,
            limits=limits,
            used=zeros,
            reserved=zeros,
            log=[],
        )
    else:
        require(current, "No open session")
        path = book.root / "sessions" / (current["id"] + ".json")
        data = json.loads(path.read_text())
        if args.action == "stop":
            require(filled(args.reason), "Give a stop reason")
            require(not book.running, "Reconcile running experiments first")
            require(not any(data["reserved"].values()), "Release outstanding reservations first")
            data.update(
                stopped=now().isoformat(), reason=args.reason, alternatives=args.alternatives
            )
        else:
            require(
                args.used or args.reserved or filled(args.note), "Supply usage or a progress note"
            )
            for field in ("used", "reserved"):
                changes = amounts(getattr(args, field))
                require(changes.keys() <= data["limits"].keys(), "Unknown resource")
                if field == "reserved":
                    for k, v in changes.items():
                        if v > data[field][k]:
                            require(
                                not current["blockers"]
                                and not book.errors
                                and v + data["used"][k] <= data["limits"][k],
                                "Reservation exceeds available authority",
                            )
                data[field].update(changes)
            data["log"].append(
                dict(
                    at=now().isoformat(),
                    used=data["used"].copy(),
                    reserved=data["reserved"].copy(),
                    note=args.note,
                    running=book.running,
                )
            )
    result = describe(data, book)
    path = book.root / "sessions" / (data["id"] + ".json")
    replace(path, (json.dumps(data, indent=2) + "\n").encode())
    return result


def configure(sub):
    actions = sub.add_subparsers(dest="action", required=True)
    start = actions.add_parser("start")
    start.add_argument("--minutes", required=True, type=int)
    start.add_argument("--limit", action="append", default=[], metavar="NAME=VALUE")
    start.add_argument("--authority", required=True)
    start.add_argument("--stop-if", required=True)
    usage = actions.add_parser("update")
    for option in ("used", "reserved"):
        usage.add_argument("--" + option, action="append", default=[], metavar="NAME=VALUE")
    usage.add_argument("--note")
    stop = actions.add_parser("stop")
    stop.add_argument("--reason", required=True)
    stop.add_argument("--alternatives")
    for action in (start, usage, stop, actions.add_parser("history")):
        action.add_argument("--json", action="store_true")
