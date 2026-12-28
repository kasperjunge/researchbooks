"""Read the Markdown book and derive its navigation and dependency graphs."""

import hashlib
import json
import posixpath
import re
from collections import defaultdict
from datetime import datetime
from graphlib import CycleError, TopologicalSorter
from pathlib import Path
from urllib.parse import quote, unquote, urlsplit

import yaml
from markdown_it import MarkdownIt

from . import annotations, inquiry, predictions, sessions
from . import field as research_field
from .common import digest, filled, require

FOLDERS = dict(
    A="annotations",
    T="theories",
    R="reflections",
    G="goals",
    Q="questions",
    H="hypotheses",
    E="experiments",
    EV="evidence",
    F="findings",
    L="literature",
    C="concepts",
)
STATES = {
    "T": "working contested retired",
    "L": "queued abstract partial full",
    "C": "working disputed established retired",
    "Q": "open answered deferred",
    "E": "planned running completed failed stopped",
    "F": "supported inconclusive withdrawn",
}
EMPTY = b"# Awaiting the first approved goal\n"
MARKDOWN = MarkdownIt()


class UniqueLoader(yaml.SafeLoader):
    def construct_mapping(self, node, deep=False):
        result = super().construct_mapping(node, deep)
        require(len(result) == len(node.value), "duplicate YAML field")
        return result


def parse(raw, required=True):
    text = raw.decode().replace("\r\n", "\n")
    if not required and not text.startswith("---\n"):
        return {}, text
    match = re.match(r"---\n(.*?)\n---(?:\n|$)", text, re.S)
    require(match, "expected YAML between --- lines")
    meta = yaml.load(match[1], Loader=UniqueLoader)
    require(isinstance(meta, dict), "expected YAML mapping")
    return meta, text[match.end() :]


def scientific_body(body):
    """Exclude explicitly labelled notes, respecting fenced Markdown code."""
    lines = body.splitlines(keepends=True)
    tokens = MARKDOWN.parse(body)
    start = None
    for i, token in enumerate(tokens):
        if token.type != "heading_open" or token.tag not in ("h1", "h2"):
            continue
        if start is not None:
            lines[start : token.map[0]] = [""] * (token.map[0] - start)
            start = None
        if token.tag == "h2" and tokens[i + 1].content == "Editorial notes":
            start = token.map[0]
    return "".join(lines[:start]).strip()


def local_links(path, text):
    for token in MARKDOWN.parse(text):
        for part in token.children or []:
            if part.type != "link_open":
                continue
            url = urlsplit(part.attrGet("href"))
            if url.scheme or url.netloc or not url.path:
                continue
            target = posixpath.normpath(posixpath.join(posixpath.dirname(path), unquote(url.path)))
            yield target


class Book:
    def __init__(self, root: Path):
        root = root.resolve()
        self.root = root
        self.errors = []
        self.missing = []
        self.artifacts = defaultdict(dict)
        self.file_hashes = {}
        self.fingerprints = {}
        self.upgrades = {}
        self.meta = {}
        self.raw = {}
        self.body = {}
        self.paths = {}
        self.kinds = {}
        self.inputs = defaultdict(set)
        self.related = defaultdict(set)
        self.reviews = {}
        self.active = None
        self.pending = {}
        self.approved = set()
        require(root.is_dir(), f"No book at {root}. Run researchbooks init first.")
        for folder in (
            *FOLDERS.values(),
            "reviews",
            "decisions",
            "chapters",
            "sessions",
            "predictions",
        ):
            require(not (root / folder).is_symlink(), f"Unexpected symlink: {folder}")
        for kind, folder in FOLDERS.items():
            for path in sorted((root / folder).glob("*.md")):
                self.load(path, kind)
        for name in ("agenda.md", "understanding.md"):
            self.load(root / name, None)
        if (root / "field.md").exists():
            self.load(root / "field.md", None)
        for path in sorted((root / "chapters").rglob("*.md")):
            self.load(path, None)
        self.goals()
        for key in self.meta:
            try:
                self.validate(key)
            except ValueError as exc:
                self.errors.append(f"{key}: {exc}")

        self.history, self.session = sessions.load(self)
        self.predictions = predictions.load(self)
        if not self.errors:
            annotations.check_links(self)
            inquiry.check_maturity(self)
        if not self.errors:
            try:
                for key in TopologicalSorter(self.inputs).static_order():
                    self.assess(key)
            except CycleError as exc:
                self.errors.append("Dependency cycle: " + " -> ".join(exc.args[1]))

        self.errors.extend(self.missing)

    def load(self, path, kind):
        name = path.relative_to(self.root).as_posix()
        key = path.stem if kind else name
        try:
            require(not path.is_symlink(), "unexpected symlink")
            raw = path.read_bytes()
            meta, body = parse(raw, bool(kind))
            if kind:
                require(
                    re.fullmatch(kind + r"[0-9]+", key) and meta.get("id") == key,
                    "ID must match filename and record type",
                )
                require(re.search(r"^# +\S", body, re.M), "missing title")
            self.paths[key] = name
            self.raw[key] = raw
            self.meta[key] = meta
            self.body[key] = body
            self.kinds[key] = kind
            self.inputs[key] = set()
        except (ValueError, OSError, yaml.YAMLError) as exc:
            self.errors.append(f"{name}: {exc}")

    def goals(self):
        goals = {k for k, v in self.kinds.items() if v == "G"}
        self.pending = {g: digest(self.raw[g]) for g in sorted(goals)}
        for path in sorted((self.root / "decisions").glob("*.md")):
            g = path.stem
            try:
                data, _ = parse(path.read_bytes())
                require(g in goals and data.get("goal") == g, "unknown or mismatched goal")
                require(data.get("sha256") == self.pending[g], "goal differs from reviewed text")
                for field in ("reviewer", "source", "statement", "timestamp"):
                    require(filled(data.get(field)), f"missing {field}")
                datetime.fromisoformat(data["timestamp"])
                require(data.get("outcome") in ("approved", "rejected", "amended"), "bad outcome")
                if data["outcome"] == "approved":
                    self.approved.add(g)
                del self.pending[g]
            except (ValueError, OSError, yaml.YAMLError) as exc:
                self.errors.append(f"decisions/{path.name}: {exc}")
        children = {}
        for g in sorted(goals):
            parent = self.meta[g].get("parent", "")
            if parent is not None and (not filled(parent) or parent not in self.approved):
                self.errors.append(f"{g}: parent must be null or an approved goal")
                continue
            if g in self.approved:
                if parent in children:
                    self.errors.append(f"{g}: competing goal approvals")
                children[parent] = g
        seen = set()
        while self.active in children and children[self.active] not in seen:
            self.active = children[self.active]
            seen.add(self.active)
        if seen != self.approved:
            self.errors.append("Disconnected or cyclic approvals")
        if (self.root / "goal.md").read_bytes() != self.raw.get(self.active, EMPTY):
            self.errors.append("goal.md must match the latest approved goal exactly")

    def connect(self, key, target, kind=None, reliance=False):
        require(filled(target) and target in self.meta, f"unknown reference {target!r}")
        require(not kind or self.kinds[target] == kind, f"expected {kind} reference, got {target}")
        if reliance and self.kinds[target] == "L":
            require(self.meta[target].get("status") != "queued", f"Unread source {target}")
        self.related[key].add(target)
        self.related[target].add(key)
        if reliance:
            self.inputs[key].add(target)

    def validate(self, key):
        m = self.meta[key]
        kind = self.kinds[key]
        if kind == "G":
            if m.get("parent") is not None:
                self.connect(key, m.get("parent"), "G")
            return
        if kind and (kind not in ("L", "C") or "goal" in m):
            self.connect(key, m.get("goal"), "G")
            require(m["goal"] in self.approved, "originating goal must be approved")
        if kind in STATES:
            require(
                m.get("status") in STATES[kind].split(), f"status must be one of {STATES[kind]}"
            )
        research_field.validate(self, key)
        inquiry.validate(self, key)
        if kind == "A":
            annotations.validate(self, key)
        if kind == "EV":
            if "experiment" in m:
                self.connect(key, m["experiment"], "E", True)
            else:
                require(
                    filled(m.get("source")) or m.get("literature"),
                    "missing experiment, literature or source",
                )
        fields = {
            "questions": ("Q", kind in ("E", "H", "F", "T")),
            "hypotheses": ("H", False),
            "evidence": ("EV", kind == "F"),
            "annotations": ("A", False),
            "findings": ("F", kind == "Q" and m.get("status") == "answered"),
            "literature": ("L", False),
            "concepts": ("C", False),
            "related_concepts": ("C", False),
            "supersedes": ("C", False),
            "depends_on": (None, False),
        }
        for field, (expected, required) in fields.items():
            values = m.get(field, [])
            require(
                isinstance(values, list) and (values or not required),
                f"{field} must be a {'nonempty ' if required else ''}list",
            )
            for value in values:
                self.connect(
                    key,
                    value,
                    expected,
                    field
                    in (
                        "depends_on",
                        "annotations",
                        "evidence",
                        "findings",
                        "literature",
                        "concepts",
                    ),
                )
        if kind in ("EV", "L"):
            pins = m.get("artifacts", [])
            require(isinstance(pins, list), "artifacts must be a list of project-relative paths")
            for item in pins:
                require(filled(item) and not Path(item).is_absolute(), "Invalid artifact path")
                self.pin(key, self.root.parent / item)
            for name in local_links(self.paths[key], scientific_body(self.body[key])):
                if not name.startswith("/") and not name.endswith(".md"):
                    self.pin(key, self.root / name)
        if not kind:
            for name in local_links(key, self.body[key]):
                if not (
                    name.startswith(
                        (
                            "findings/",
                            "literature/",
                            "concepts/",
                            "theories/",
                            "reflections/",
                            "annotations/",
                        )
                    )
                    and name.endswith(".md")
                ):
                    continue
                target = Path(name).stem
                require(self.paths.get(target) == name, f"missing record {name}")
                self.connect(key, target, reliance=True)

    def pin(self, key, path):
        project = self.root.resolve().parent
        try:
            real = path.resolve()
            require(real.is_relative_to(project), "Artifact escapes project")
            name = (
                Path(posixpath.normpath(path.absolute().as_posix()))
                .relative_to(self.root.parent.absolute())
                .as_posix()
            )
            label = "artifact:" + name
            if label not in self.file_hashes:
                if not real.is_file():
                    self.file_hashes[label] = None
                    self.missing.append(f"{key}: missing artifact {name}")
                else:
                    with real.open("rb") as stream:
                        self.file_hashes[label] = hashlib.file_digest(stream, "sha256").hexdigest()
            self.artifacts[key][label] = self.file_hashes[label]
        except (OSError, RuntimeError) as exc:
            raise ValueError(f"Cannot read artifact {path}: {exc}") from exc

    def science(self, key):
        """Keep research prose by default, excluding explicit editorial sections."""
        meta = self.meta[key].copy()
        if self.kinds[key] == "E":
            meta.pop("status", None)
        return yaml.safe_dump(meta, sort_keys=True) + scientific_body(self.body[key])

    def fingerprint(self, key):
        if self.kinds[key] in ("E", "EV", "F", "L", "C", "T", "R", "A"):
            if key not in self.fingerprints:
                self.fingerprints[key] = "science:" + digest(self.science(key).encode())
            return self.fingerprints[key]
        return digest(self.raw[key])

    def receipt(self, key):
        return self.root / "reviews" / (quote(key, safe="") + ".json")

    def snapshot(self, key):
        snapshot = {k: self.fingerprint(k) for k in sorted(self.inputs[key])} | self.artifacts[key]
        if self.kinds[key] == "A":
            snapshot["annotation:" + key] = self.fingerprint(key)
        return snapshot

    def assess(self, key):
        path = self.receipt(key)
        previous = {}
        if path.exists():
            try:
                data = json.loads(path.read_text())
                require(
                    isinstance(data, dict)
                    and data.get("path") == self.paths[key]
                    and filled(data.get("reason"))
                    and isinstance(data.get("inputs"), dict),
                    "invalid review receipt",
                )
                previous = data["inputs"]
            except (ValueError, OSError) as exc:
                self.errors.append(f"{path.name}: {exc}")
                return
        current = self.snapshot(key)
        # Legacy receipts name raw file digests. Accept an exact byte match.
        for source in self.inputs[key]:
            if current[source].startswith("science:") and previous.get(source) == digest(
                self.raw[source]
            ):
                previous[source] = current[source]
                self.upgrades[key] = data
        changed = sorted(
            k
            for k in current.keys() | previous.keys()
            if k not in current or k not in previous or previous[k] != current[k]
        )
        waiting = sorted(self.inputs[key] & self.reviews.keys())
        if changed or waiting:
            self.reviews[key] = {"changed": changed, "waiting_for": waiting}

    @property
    def running(self):
        return sorted(
            k for k, m in self.meta.items() if self.kinds[k] == "E" and m.get("status") == "running"
        )

    def status(self):

        blockers = self.errors.copy()
        if not self.active:
            blockers.append("Awaiting first human-approved goal")
        if self.session:
            blockers.extend(self.session["blockers"])
        return dict(
            blockers=blockers,
            session=self.session,
            inquiry=inquiry.summary(self) if not self.errors else None,
            field=research_field.summary(self),
            predictions=predictions.summary(self),
            active=self.active,
            goal=self.body.get(self.active),
            pending=self.pending,
            reviews=self.reviews,
            running=self.running,
            agenda=self.body.get("agenda.md"),
        )

    def impact(self, key):
        reverse = defaultdict(set)
        for node, inputs in self.inputs.items():
            for item in inputs:
                reverse[item].add(node)
        for node, files in self.artifacts.items():
            for item in files:
                reverse[item].add(node)
        result = set()
        todo = [key]
        while todo:
            new = reverse[todo.pop()] - result
            result.update(new)
            todo.extend(new)
        return sorted(result)
