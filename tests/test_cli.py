import json
import sys

import pytest
import yaml

from researchbooks.book import FOLDERS
from researchbooks.cli import main


@pytest.fixture
def run(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)

    def call(*args, code=0):
        monkeypatch.setattr(sys, "argv", ["researchbooks", *args, "--json"])
        result = main()
        output = json.loads(capsys.readouterr().out)
        assert result == code, output
        return output

    call("init")
    return call


def record(key, **fields):
    from pathlib import Path

    kind = key.rstrip("0123456789")
    if kind != "G":
        fields["goal"] = "G001"
    path = Path("researchbook") / FOLDERS[kind] / (key + ".md")
    path.write_text(
        "---\n" + yaml.safe_dump(dict(id=key, **fields)) + f"---\n# {key}\n\nObservation.\n"
    )
    return path


def decide(run, key, outcome="approved", sha=None, code=0):
    return run(
        "decide",
        key,
        outcome,
        "--sha256",
        sha or run("status")["pending"][key],
        "--reviewer",
        "Test researcher",
        "--statement",
        outcome,
        "--source",
        "fixture",
        code=code,
    )


@pytest.fixture
def active(run, tmp_path):
    record("G001", parent=None)
    decide(run, "G001")
    return tmp_path / "researchbook"


def test_first_goal(run, tmp_path):
    assert run("status")["blockers"]
    run("init", code=1)
    decide(run, "G001", code=1)
    old = run("status")["pending"]["G001"]
    record("G001", parent=None)
    decide(run, "G001", sha=old, code=1)
    decide(run, "G001", "amended")
    record("G002", parent=None)
    decide(run, "G002")
    assert run("status")["active"] == "G002"
    (tmp_path / "researchbook/goal.md").write_text("wrong")
    assert run("status", code=1)["blockers"]


def test_revisions(run, active):
    record("G002", parent="G001")
    decide(run, "G002", "rejected")
    assert run("status")["active"] == "G001"
    record("G003", parent="G001")
    record("G004", parent="G001")
    record("Q001", status="open")
    decide(run, "G003")
    decide(run, "G004", code=1)
    assert run("status")["active"] == "G003"
    (active / "goals/G001.md").write_text((active / "goals/G001.md").read_text() + "edited")
    assert "differs" in str(run("check", code=1))


def review(run, key, code=0):
    return run("review", key, "--reason", "Checked against source", code=code)


def test_handoff(run, active):
    record("Q001", status="open")
    record("H001", questions=["Q001"])
    record("E001", questions=["Q001"], hypotheses=["H001"], status="running")
    assert run("status")["running"] == ["E001"]
    record("E001", questions=["Q001"], hypotheses=["H001"], status="completed")
    ev = record("EV001", experiment="E001")
    record("EV002", source="Archive vol. 2, p. 3")
    for n in ("001", "002"):
        record("F" + n, status="inconclusive", questions=["Q001"], evidence=["EV" + n])
    record("Q001", status="answered", findings=["F001"])
    (active / "chapters/c.md").write_text("[claim](../findings/F001.md#result)")
    (active / "agenda.md").write_text("[other](findings/F002.md)")
    assert run("related", "H001")["related"] == ["E001", "G001", "Q001"]
    assert run("impact", "E001")["affected"] == ["EV001", "F001", "Q001", "chapters/c.md"]
    assert run("impact", "H001")["affected"] == []
    review(run, "F001", code=1)
    (active / "reviews").rmdir()
    for key in ["EV001", "F001", "Q001", "chapters/c.md", "F002", "agenda.md"]:
        review(run, key)
    assert not run("check")["reviews"]
    ev.write_text(ev.read_text() + "correction")
    queue = run("status")["reviews"]
    assert set(queue) == {"F001", "Q001", "chapters/c.md"}
    assert queue["Q001"]["waiting_for"] == ["F001"]
    assert run("check")["reviews"] == queue
    review(run, "F001")
    assert not run("status")["reviews"]
    record("F001", status="withdrawn", questions=["Q001"], evidence=["EV002"])
    review(run, "findings/F001.md")
    assert set(run("status")["reviews"]) == {"Q001", "chapters/c.md"}
    (active / "agenda.md").write_text("No dependencies")
    assert run("status")["reviews"]["agenda.md"]["changed"] == ["F002"]


@pytest.mark.parametrize(
    "kind,fields",
    [
        ("Q", dict(status="answered")),
        ("Q", dict(status="bad")),
        ("E", dict(status="planned", questions="Q001")),
        ("H", dict(questions=["G001"])),
        ("EV", {}),
        ("F", dict(questions=["Q001"], evidence=[], status="supported")),
        ("H", dict(questions=["Q999"])),
        ("EV", dict(source="x", depends_on=["EV001"])),
    ],
)
def test_bad_structure(run, active, kind, fields):
    record("Q001", status="open")
    record(kind + "001", **fields)
    assert run("check", code=1)["errors"]


def test_bad_yaml_and_missing_link(run, active):
    (active / "agenda.md").write_text("[lost](findings/F999.md)")
    (active / "questions/Q001.md").write_text("---\nid: Q001\nid: Q001\n---\n# X")
    assert len(run("check", code=1)["errors"]) == 2


def test_checkout_without_empty_directories(run, tmp_path):
    root = tmp_path / "researchbook"
    (root / "decisions").rmdir()
    record("G001", parent=None)
    decide(run, "G001")
    assert run("status")["active"] == "G001"


def test_competing_approvals_block_work(run, active):
    record("G002", parent="G001")
    record("G003", parent="G001")
    sha = run("status")["pending"]["G003"]
    decide(run, "G002")
    original = (active / "decisions/G002.md").read_text()
    data = yaml.safe_load(original.split("---")[1])
    data.update(goal="G003", sha256=sha)
    (active / "decisions/G003.md").write_text("---\n" + yaml.safe_dump(data) + "---\n")
    assert "competing" in str(run("status", code=1)["blockers"])


def test_archive_sources_without_experiment(run, active):
    record("Q001", status="open")
    record("EV001", source="Register A, 1920 edition, p. 12")
    record("EV002", source="Register B, 1921 edition, p. 10")
    record("F001", status="inconclusive", questions=["Q001"], evidence=["EV001", "EV002"])
    (active / "understanding.md").write_text("[Accounts disagree](findings/F001.md)")
    assert run("impact", "EV002")["affected"] == ["F001", "understanding.md"]
    review(run, "F001")
    review(run, "understanding.md")
    assert run("check") == {"valid": True, "errors": [], "reviews": {}}


def start(run, code=0):
    return run(
        "session",
        "start",
        "--minutes",
        "50",
        "--authority",
        "chat approval",
        "--stop-if",
        "researcher asks",
        "--limit",
        "disk_mib=2048",
        code=code,
    )


def test_timed_session(run, active, monkeypatch):
    from datetime import UTC, datetime, timedelta

    from researchbooks import sessions

    t = datetime(2026, 1, 1, tzinfo=UTC)
    monkeypatch.setattr(sessions, "now", lambda: t)
    window = start(run)
    assert window["seconds_left"] == 3000
    start(run, code=1)
    run("session", "update", "--used", "disk_mib=100", "--reserved", "disk_mib=200")
    t += timedelta(minutes=10)
    current = run("status")["session"]
    assert current["seconds_left"] == 2400 and current["remaining"] == {"disk_mib": 1748}
    run("session", "update", "--reserved", "disk_mib=2000", code=1)
    run("session", "stop", "--reason", "early", code=1)
    run("session", "update", "--reserved", "disk_mib=0")
    run("session", "stop", "--reason", "early", code=1)
    t += timedelta(minutes=41)
    assert run("status")["session"]["state"] == "expired"
    assert run("status")["blockers"]
    run("session", "update", "--reserved", "disk_mib=1", code=1)
    run("session", "stop", "--reason", "deadline")
    assert run("status")["session"] is None
    assert start(run)["id"] == "S002"
    assert len(run("session", "history")["sessions"]) == 2


def test_session_limits(run, active):
    start(run)
    record("Q001", status="open")
    record("E001", questions=["Q001"], status="running")
    run("session", "update", "--used", "disk_mib=nan", code=1)
    run("session", "update", "--used", "disk_mib=2048")
    assert run("status")["blockers"]
    stop = (
        "session",
        "stop",
        "--reason",
        "storage exhausted",
        "--alternatives",
        "No space for results",
    )
    run(*stop, code=1)
    record("E001", questions=["Q001"], status="stopped")
    assert run(*stop)["state"] == "closed"


def test_session_needs_approved_goal(run):
    start(run, code=1)


def test_predictions(run, active):
    record("Q001", status="open")
    exp = record("E001", questions=["Q001"], status="planned")
    run("predict", "E001", "first")
    exp.write_text(exp.read_text() + "different method")
    assert run("status")["predictions"]["E001"]["protocol_changed"]
    run("predict", "E001", "revised")
    exp.write_text(exp.read_text().replace("planned", "running"))
    assert not run("status")["predictions"]["E001"]["protocol_changed"]
    run("predict", "E001", "too late", code=1)
    exp.write_text(exp.read_text().replace("running", "completed"))
    run("outcome", "E001", "surprise", code=1)
    record("EV001", experiment="E001")
    run("outcome", "E001", "surprise", "--evidence", "EV001", code=1)
    review(run, "EV001")
    run("outcome", "E001", "surprise", "--evidence", "EV001")
    history = run("predictions", "E001")["history"]
    assert history[0]["prediction"] == "first"
    assert history[0]["protocol"] != history[1]["protocol"]
    assert history[2]["previous"] == history[1]["digest"]
    assert history[2]["outcome"] == "surprise"
    run("outcome", "E001", "rewrite", "--evidence", "EV001", code=1)
    p = sorted((active / "predictions").glob("*.json"))[0]
    p.write_text(p.read_text().replace("first", "edited"))
    assert run("check", code=1)["errors"]


def test_artifacts_and_editorial_notes(run, active):
    record("Q001", status="open")
    exp = record("E001", questions=["Q001"], status="running")
    ev = record("EV001", experiment="E001", artifacts=["other.csv"])
    ev.write_text(ev.read_text() + "[result](../../raw%20data.json)")
    source = active.parent / "raw data.json"
    source.write_text("1")
    other = active.parent / "other.csv"
    other.write_text("data")
    record("F001", status="supported", questions=["Q001"], evidence=["EV001"])
    review(run, "EV001")
    review(run, "F001")
    exp.write_text(
        exp.read_text().replace("running", "completed") + "\n## Editorial notes\ncopy edit\n"
    )
    assert not run("check")["reviews"]
    source.write_text("2")
    queue = run("status")["reviews"]
    assert queue["EV001"]["changed"] == ["artifact:raw data.json"]
    assert queue["F001"]["waiting_for"] == ["EV001"]
    review(run, "EV001")
    assert not run("status")["reviews"]
    exp.write_text(exp.read_text() + "\n## Method\nChanged dose")
    assert run("status")["reviews"]["EV001"]["changed"] == ["E001"]
    other.unlink()
    assert run("check", code=1)["errors"]
    run("review", "EV001", "--reason", "missing", code=1)


def test_artifact_outside_project(run, active):
    record("EV001", source="not local", artifacts=["../outside"])
    assert "escapes" in str(run("check", code=1))


def test_receipt_migration(run, active):
    from researchbooks.common import digest

    record("Q001", status="open")
    exp = record("E001", questions=["Q001"], status="planned")
    (active.parent / "data.json").write_text("1")
    record("EV001", experiment="E001", artifacts=["data.json"])
    receipt = active / "reviews/EV001.json"
    receipt.write_text(
        json.dumps(
            dict(
                path="evidence/EV001.md",
                inputs={"E001": digest(exp.read_bytes())},
                reason="original",
            )
        )
    )
    assert run("impact", "artifact:data.json")["affected"] == ["EV001"]
    result = run("upgrade-receipts")
    assert result["upgraded"] == ["EV001"]
    assert run("upgrade-receipts")["upgraded"] == []
    exp.write_text(exp.read_text() + "\n## Editorial notes\ncopy edit\n")
    assert run("check")["reviews"]["EV001"]["changed"] == ["artifact:data.json"]
    assert json.loads(receipt.read_text())["reason"] == "original"


def test_missing_output_does_not_prevent_session_close(run, active):
    start(run)
    record("EV001", source="file", artifacts=["output.json"])
    run("check", code=1)
    run("session", "update", "--reserved", "disk_mib=10", code=1)
    run(
        "session",
        "stop",
        "--reason",
        "Missing input",
        "--alternatives",
        "No other material available",
    )


def test_outcome_detects_later_correction(run, active):
    record("Q001", status="open")
    record("E001", questions=["Q001"], status="planned")
    run("predict", "E001", "Control wins")
    record("E001", questions=["Q001"], status="completed")
    ev = record("EV001", experiment="E001")
    review(run, "EV001")
    run("outcome", "E001", "Control won", "--evidence", "EV001")
    ev.write_text(ev.read_text() + "Correction")
    assert run("status")["predictions"]["E001"]["evidence_changed"] == ["EV001"]


def test_field_before_approval(run, tmp_path):
    root = tmp_path / "researchbook"
    source = root / "literature/L001.md"
    source.write_text("""---
id: L001
status: abstract
citation: Example study
source: Archive 1
claims: Cooler sites
assessment: Seasonal differences unclear
---
# Example
""")
    (root / "concepts/C001.md").write_text("""---
id: C001
status: disputed
definition: Difference in midday temperature
literature: [L001]
---
# Cooling
""")
    (root / "field.md").write_text("""---
objective: Explain cooling
next_search: Compare summer and winter
searches:
  - date: 2026-12-01
    where: Local archive
    query: street shade
    limits: English abstracts only
    sources: [L001]
---
# Field
[Cooling](concepts/C001.md)
""")
    assert run("status")["active"] is None
    data = run("field")
    assert data["last_search"] == "2026-12-01"
    assert data["disputed"] == ["C001"]
    assert data["records"]["L001"]["assessment"] == "Seasonal differences unclear"
    assert run("impact", "L001")["affected"] == ["C001", "field.md"]
    review(run, "C001")
    review(run, "field.md")
    source.write_text(source.read_text().replace("Cooler sites", "Warmer sites"))
    assert run("check")["reviews"]["field.md"]["waiting_for"] == ["C001"]


def test_unread_source_and_contribution(run, active):
    fields = dict(citation="Example", source="Archive 1")
    record("L001", status="queued", **fields)
    assert run("status")["field"]["queued"] == ["L001"]
    record("EV001", literature=["L001"])
    assert "Unread source" in str(run("check", code=1))
    record("L001", status="full", claims="Cools", **fields)
    assert "assessment" in str(run("check", code=1))
    record("L001", status="full", claims="Cools", assessment="Limited scope", **fields)
    record("Q001", status="open")
    finding = dict(
        questions=["Q001"], status="supported", evidence=["EV001"], contribution="extension"
    )
    record("F001", **finding)
    assert "comparison" in str(run("check", code=1))
    record("F001", **finding, literature=["L001"], comparison="New location")
    assert run("field")["contributions"]["F001"]["comparison"] == "New location"
    assert run("impact", "L001")["affected"] == ["EV001", "F001"]


def test_existing_book_field_initialization(run, active):
    for folder in ("literature", "concepts"):
        (active / folder).rmdir()
    (active / "field.md").unlink()
    assert not run("status")["field"]["initialized"]
    assert run("field", "--init")["initialized"]
    p = active / "field.md"
    p.write_text(p.read_text() + "\nPersonal note.")
    assert "Personal note." in run("field", "--init")["map"]


def test_concept_revision(run, active):
    record("C001", status="retired", definition="Older definition")
    record("C002", status="working", definition="A subset", supersedes=["C001"])
    record("C003", status="working", definition="Another subset", related_concepts=["C002"])
    assert "C002" in run("related", "C001")["related"]
    assert not run("impact", "C001")["affected"]
    record("Q001", status="open", concepts=["C002"])
    assert run("impact", "C002")["affected"] == ["Q001"]


def test_documented_field_workflow(run, tmp_path, active):
    import re
    from pathlib import Path

    guide = Path(__file__).resolve().parents[1] / "skills/researchbooks/references/field.md"
    examples = re.findall(r"```markdown\n(.*?)```", guide.read_text(), re.S)
    for name, text in zip(
        ["field.md", "literature/L001.md", "concepts/C001.md"], examples, strict=True
    ):
        (active / name).write_text(text)
    assert run("field")["last_search"] == "2026-12-01"
    review(run, "C001")
    review(run, "field.md")
    record("Q001", status="open", concepts=["C001"])
    review(run, "Q001")
    source = active / "literature/L001.md"
    source.write_text(source.read_text().replace("cooler pavement", "warmer pavement"))
    assert set(run("check")["reviews"]) == {"C001", "field.md", "Q001"}


def test_field_survives_revision(run, active):
    record(
        "L001",
        status="partial",
        citation="Paper",
        source="Archive 1",
        claims="Cooling",
        assessment="Needs controls",
    )
    record("G002", parent="G001")
    decide(run, "G002")
    assert run("status")["field"]["uncited"] == ["L001"]
    assert run("field")["records"]["L001"]["goal"] == "G001"


def test_strategy_cycle(run, active):
    goal = (active / "goal.md").read_bytes()
    assert run("inquiry")["strategy"]["due"]
    record("Q001", status="open")
    args = (
        "reflect",
        "--progress",
        "Small gains",
        "--priority",
        "Try fresh data",
        "--alternative",
        "Tune optimizer",
        "--revisit",
        "When fresh sources run out",
    )
    assert run(*args)["created"] == "R001"
    assert not run("status")["inquiry"]["strategy"]["due"]
    for i in range(1, 4):
        record(f"E00{i}", questions=["Q001"], status="completed")
    info = run("inquiry")
    assert info["strategy"]["due"] and info["strategy"]["questions"] == {"Q001": 3}
    assert info["queue"]["missing_evidence"] == ["E001", "E002", "E003"]
    assert run(*args)["created"] == "R002"
    run("review", "R002", "--reason", "Compared the completed runs")
    assert not run("inquiry")["strategy"]["due"]
    assert (active / "goal.md").read_bytes() == goal
    record("G002", parent="G001")
    decide(run, "G002")
    assert run("inquiry")["strategy"]["latest"] is None


def test_theory_and_finish(run, active):
    def new(kind, fields, code=0):
        return run("new", kind, "Test", "--body", "Details", "--fields", fields, code=code)

    new("Q", "{}")
    new("T", "{questions: [Q001]}", code=1)
    assert not (active / "theories/T001.md").exists()
    for _ in range(2):
        new("T", "{questions: [Q001], assumptions: stable, explains: heat, falsifier: snow}")
    new("E", "{questions: [Q001], expectations: {T001: hot, T002: hot}}", code=1)
    new("E", "{questions: [Q001], expectations: {T001: hot, T002: cold}}")
    run("review", "E001", "--reason", "Checked predictions")
    run("predict", "E001", "Hot")
    path = active / "experiments/E001.md"
    path.write_text(path.read_text().replace("status: planned", "status: running"))
    new("EV", "{experiment: E001}")
    run("finish", "E001", "--outcome", "Hot", code=1)
    run("review", "EV001", "--reason", "Verified thermometer")
    run("finish", "E001", code=1)
    assert "running" in path.read_text()
    assert run("finish", "E001", "--outcome", "Hot")["evidence"] == ["EV001"]
    assert run("predictions", "E001")["history"][-1]["outcome"] == "Hot"
    new(
        "F",
        "{questions: [Q001], evidence: [EV001], status: supported, supports: [T001], "
        "challenges: [T002], maturity: prospective, scope: noon, limitations: local, "
        "justification: forecast}",
    )
    run("review", "F001", "--reason", "Matches test")
    info = run("inquiry")
    assert info["theories"]["T001"]["supports"] == ["F001"]
    assert info["theories"]["T002"]["challenges"] == ["F001"]
    assert info["theories"]["T002"]["tests"] == ["E001"]
    t = active / "theories/T001.md"
    t.write_text(t.read_text() + "New assumptions")
    assert run("inquiry")["queue"]["drift"] == ["E001"]
    assert not run("inquiry")["theories"]["T001"]["supports"]
    run("review", "E001", "--reason", "Still applies")
    assert run("status")["predictions"]["E001"]["protocol_changed"]


def test_replication_provenance(run, active):
    record("Q001", status="open")
    record("E001", questions=["Q001"], status="completed")
    record("EV001", experiment="E001")
    record(
        "E002",
        questions=["Q001"],
        status="completed",
        replicates="E001",
        changed="site",
        held_fixed="time",
    )
    record("EV002", experiment="E002")
    fields = dict(
        questions=["Q001"],
        status="supported",
        scope="Two sites",
        limitations="One day",
        justification="Matched design",
    )
    record("F001", **fields, evidence=["EV002"], maturity="replicated")
    assert "original" in run("check", code=1)["errors"][0]
    record("F001", **fields, evidence=["EV002"], maturity="prospective")
    assert "forecast" in run("check", code=1)["errors"][0]
    record("F001", **fields, evidence=["EV001", "EV002"], maturity="replicated")
    assert run("inquiry")["maturity"] == {"replicated": 1}
    assert "F001" in run("impact", "E001")["affected"]


def test_finish_rollback(run, active, monkeypatch):
    record("Q001", status="open")
    record("E001", questions=["Q001"], status="planned")
    run("predict", "E001", "Hot")
    path = record("E001", questions=["Q001"], status="running")
    record("EV001", experiment="E001")
    run("review", "EV001", "--reason", "Measurement checked")

    def fail(*args):
        raise OSError("no space")

    monkeypatch.setattr("researchbooks.predictions.write", fail)
    run("finish", "E001", "--outcome", "Cold", code=1)
    assert "running" in path.read_text()


def test_inferred_links_and_old_books(run, active):
    record("Q001", status="open")
    record("E001", questions=["Q001"], status="completed")
    record("EV001", experiment="E001")
    (active / "reflections").rmdir()
    (active / "theories").rmdir()
    run("new", "F", "First finding", "--fields", "{evidence: [EV001]}", "--body", "Initial result.")
    run(
        "new",
        "E",
        "Repeat",
        "--fields",
        "{replicates: E001, changed: location, held_fixed: time}",
        "--body",
        "Repeat at noon.",
    )
    assert set(run("related", "Q001")["related"]) >= {"E001", "E002", "F001"}
    info = run("inquiry")
    assert info["tests"]["E002"]["replicates"] == "E001"
    assert info["queue"]["unclassified"] == ["F001"]
    assert run("check")["valid"]


def test_annotation_preserves_frozen_history(run, active):
    record("Q001", status="open")
    record(
        "T001",
        status="working",
        questions=["Q001"],
        assumptions="Dry",
        explains="Heat",
        falsifier="Cold",
    )
    for n in (1, 2):
        exp = f"E00{n}"
        ev = f"EV00{n}"
        record(exp, status="planned", questions=["Q001"])
        run("predict", exp, "Hot")
        record(exp, status="completed", questions=["Q001"])
        record(ev, experiment=exp)
        run("review", ev, "--reason", "Checked")
        run("outcome", exp, "Hot", "--evidence", ev)

    def frozen():
        return {
            p: p.read_bytes()
            for folder in ("predictions", "experiments")
            for p in (active / folder).iterdir()
        }

    before = frozen()
    (active / "annotations").rmdir()
    result = run(
        "annotate",
        "E002",
        "--reason",
        "Methods match",
        "--replicates",
        "E001",
        "--changed",
        "District",
        "--held-fixed",
        "Hour",
        "--theory",
        "T001",
        "Consistent",
        "--evidence",
        "EV002",
    )
    assert result["created"] == "A001"
    assert "A001" in run("related", "E002")["related"]
    assert run("inquiry")["theories"]["T001"]["retrospective_annotations"] == []
    run("review", "A001", "--reason", "Read both protocols")
    data = run("inquiry")
    assert data["tests"]["E002"]["retrospective_replication_of"] == "E001"
    assert data["theories"]["T001"]["retrospective_tests"] == ["E002"]
    assert data["tests"]["E002"]["replicates"] is None
    assert data["tests"]["E002"]["expectations"] == {}
    assert data["annotations"]["A001"]["record"]["replicates"] == "E001"
    assert data["theories"]["T001"]["tests"] == []
    assert data["theories"]["T001"]["retrospective_annotations"] == ["A001"]
    assert data["queue"]["drift"] == []
    assert frozen() == before
    fields = dict(
        status="supported",
        questions=["Q001"],
        annotations=["A001"],
        maturity="replicated",
        scope="Noon",
        limitations="Two sites",
        justification="Same method",
    )
    record("F001", evidence=["EV002"], **fields)
    assert "original" in run("check", code=1)["errors"][0]
    record("F001", evidence=["EV001", "EV002"], **fields)
    run("review", "F001", "--reason", "Reviewed both results")
    assert "F001" in run("impact", "T001")["affected"]
    note = active / "annotations/A001.md"
    note.write_text(note.read_text() + "Correction\n")
    assert run("check")["reviews"]["F001"]["waiting_for"] == ["A001"]
    assert run("inquiry")["theories"]["T001"]["retrospective_annotations"] == []
    assert frozen() == before


def test_reject_invalid_annotations(run, active):
    record("Q001", status="open")
    record("E001", questions=["Q001"], status="completed")
    record(
        "E002",
        questions=["Q001"],
        status="completed",
        replicates="E001",
        changed="Day",
        held_fixed="Site",
    )
    record("E003", questions=["Q001"], status="running")
    record("E004", questions=["Q001"], status="completed")
    base = ["--changed", "Day", "--held-fixed", "Site", "--reason", "Repeat"]
    for target, source in (
        ("E001", "E001"),
        ("E001", "E002"),
        ("E003", "E001"),
        ("E001", "E003"),
        ("E002", "E004"),
    ):
        run("annotate", target, "--replicates", source, *base, code=1)
    run("annotate", "E001", "--replicates", "E004", "--reason", "Repeat", code=1)
    run("annotate", "E001", "--theory", "E002", "Later", "--reason", "Repeat", code=1)
    run("annotate", "E001", "--reason", "No links", code=1)
    assert not list((active / "annotations").iterdir())
    assert run("check")["valid"]


def test_annotation_is_not_a_forecast(run, active):
    record("Q001", status="open")
    record("E001", questions=["Q001"], status="completed")
    record("EV001", experiment="E001")
    record(
        "T001",
        status="working",
        questions=["Q001"],
        assumptions="Dry",
        explains="Heat",
        falsifier="Cold",
    )
    record("G002", parent="G001")
    decide(run, "G002")
    run("annotate", "E001", "--theory", "T001", "Fits", "--reason", "Reanalysis")
    assert run("inquiry")["annotations"]["A001"]["record"]["goal"] == "G001"
    assert run("predictions", "E001")["history"] == []
    record(
        "F001",
        questions=["Q001"],
        status="supported",
        evidence=["EV001"],
        annotations=["A001"],
        maturity="prospective",
        scope="Noon",
        limitations="One site",
        justification="Later analysis",
    )
    assert "forecast" in run("check", code=1)["errors"][0]
