import json
import shutil
import subprocess
import sys
from pathlib import Path


def test_cool_streets(tmp_path):
    example = Path(__file__).resolve().parents[1] / "examples" / "cool-streets"
    shutil.copytree(example, tmp_path, dirs_exist_ok=True)

    def cli(*args):
        return subprocess.check_output(
            [str(Path(sys.executable).with_name("researchbooks")), *args],
            cwd=tmp_path,
            text=True,
        )

    assert not json.loads(cli("check", "--json"))["reviews"]
    artifact = "artifact:results/temperatures.csv"
    assert json.loads(cli("impact", artifact, "--json"))["affected"] == ["EV001", "F001"]
    results = tmp_path / "results"
    shutil.copyfile(results / "corrected.csv", results / "temperatures.csv")
    assert cli("check").strip() in (example / "README.md").read_text()
    reviews = json.loads(cli("check", "--json"))["reviews"]
    assert set(reviews) == {"EV001", "F001"}
    assert reviews["EV001"]["changed"] == [artifact]
    assert reviews["F001"]["waiting_for"] == ["EV001"]
