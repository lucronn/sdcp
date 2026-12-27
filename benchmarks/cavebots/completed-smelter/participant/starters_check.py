"""Play the four starter games or verify the two players' saved replies."""
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
CAVE = HERE.parents[1]
DATE = "2032-12-28"
SALT = "smelter-roster-dec28-v1"
RECORDER = "599018002efdc0c9cefba3a83499e164fe36d1ef9f8f8d5bcd13d9abbe031b27"


def notebooks():
    trial = json.loads((HERE / "package.json").read_bytes())["notebook"]
    selected = json.loads((CAVE / "sampled-block-votes/dig-rows/nearby/package.json").read_bytes())["notebook"]
    return trial, selected


def verify(folder):
    trial, selected = notebooks()
    run = json.loads((folder / "practice.json").read_bytes())
    assert (run["practice_date"], run["practice_seed_salt"]) == (DATE, SALT)
    report = json.loads((folder / "comparison/comparison.json").read_bytes())
    assert (report["driver_notebook"], report["comparison_notebook"]) == (trial, selected)
    card = {
        "date": DATE, "salt": SALT, "driver": trial, "comparison": selected,
        "recorder": RECORDER, "status": report["status"],
        "checked_before_stop": report["matched_prefix"], "first_stop": report["first_stop"],
    }
    if report["status"] == "matched_observations":
        sys.path.insert(0, str(CAVE / "sampled-block-votes/purchase"))
        from starters import check_circuit
        card["games"] = check_circuit(folder, DATE, SALT, trial, selected)
    else:
        stop = report["first_stop"]
        assert stop and stop["reason"] == report["status"]
        if stop["reason"] == "different_action":
            witness = [json.loads(line) for line in (folder / "comparison/turns.jsonl").read_text().splitlines()]
            assert witness[-1] == stop and len(witness) - 1 == report["matched_prefix"]
            assert all(row["driver"] == row["comparison"] for row in witness[:-1])
            assert stop["driver"] != stop["comparison"]
            assert sha256((folder / "comparison/difference.jpg").read_bytes()).hexdigest() == stop["image_sha256"]
    return card


def play(folder, harness, kit, trial, selected):
    assert sha256(harness.read_bytes()).hexdigest() == RECORDER
    assert tuple(sha256(p.read_bytes()).hexdigest() for p in (trial, selected)) == notebooks()
    with folder.with_suffix(".log").open("x") as log:
        subprocess.run([
            sys.executable, "-B", harness, trial, folder, "--official", kit, "--game", "all",
            "--minutes", ".5", "--practice-date", DATE, "--practice-seed-salt", SALT,
            "--hash-frames", "--compare-notebook", selected,
        ], cwd=harness.parent, stdout=log, stderr=subprocess.STDOUT, check=True)
    return verify(folder)


if __name__ == "__main__":
    if sys.argv[1:2] == ["--verify"]:
        result = verify(Path(sys.argv[2]))
    else:
        result = play(*(Path(s).resolve() for s in sys.argv[1:]))
    print(json.dumps(result, indent=2))
