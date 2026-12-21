"""Recompute the applicable promotion gates from the published first attempts."""

from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import tarfile
from tempfile import TemporaryDirectory

from audit import Episode, read, read_positions

HERE = Path(__file__).resolve().parent
GATES = HERE / "qualification"
BENCH = HERE.parents[2]
FLAT = BENCH / "falling-blocks/placement"
sys.path.insert(0, str(FLAT))
from check_games import contents, measure_episode, pictured_outcomes


def plain(winner, ids):
    config = read(FLAT / "protocol.json")["settings"]["original"]
    records = {}
    for role in ("single", winner):
        archive = GATES / f"plain-{role}.tar.xz"
        rules = dict(
            notebook=ids[role],
            game=config["id"],
            day=config["day"],
            seconds=180,
            rules=config["info"],
        )
        run = measure_episode(archive, rules)
        files = contents(archive)
        witnesses, ending = pictured_outcomes(
            files, config["info"]["viewport"], run["clears"], run["terminal"]
        )
        receipt = json.loads(files["practice.json"])
        assert receipt["steps"] == 899 and receipt["seed"] == 3159956617
        assert not any(receipt[k] for k in ("agent_errors", "refused", "dropped"))
        assert all(w["verified"] for w in witnesses)
        records[role] = dict(
            decisions=receipt["steps"],
            seed=receipt["seed"],
            rows=sum(e["rows"] for e in run["clears"]),
            witnesses=witnesses,
            ending=ending,
            terminal=run["terminal"],
            source=ids[role],
            archive=sha256(archive.read_bytes()).hexdigest(),
        )
    a, b = records["single"], records[winner]
    survived = b["terminal"] is None or (
        a["terminal"] is not None and b["terminal"]["frame"] >= a["terminal"]["frame"]
    )
    return dict(games=records, qualifies=b["rows"] >= a["rows"] and survived)


def breakout(winner, ids):
    from results import measure

    pair = {
        r: measure("bricks", GATES / "breakout" / r, ids[r]) for r in ("single", winner)
    }
    a, b = pair["single"], pair[winner]
    assert (
        a["verified_movement_s"] is not None
        and a["first_confirmed_brick_loss_s"] is not None
    )
    return dict(
        games=pair,
        qualifies=(
            not b["missing_decision_frames"]
            and b["start_requests_s"] == a["start_requests_s"]
            and b["verified_movement_s"] is not None
            and b["verified_movement_s"] <= 4
            and b["first_confirmed_brick_loss_s"] is not None
        ),
    )


def circuit(winner, ids):
    sys.path.insert(0, str(BENCH / "crate-pushing/goal-check"))
    from roster import compare_circuits, read_circuit

    a, b = (read_circuit(GATES / "stock" / r, ids[r]) for r in ("single", winner))
    result = compare_circuits(a, b)
    return dict(games=result, qualifies=all(r["qualifies"] for r in result.values()))


def installed(winner, ids):
    camera = {
        **read(HERE.parent / "cameras.json")["A"],
        "day": "2026-12-22",
        "seed_salt": "tetris-preview-first",
    }
    before = Episode(HERE / ("known-" + winner), ids[winner], seconds=60)
    after = Episode(GATES / "installed", ids[winner], seconds=60)
    trial, repeat = [read_positions(e, camera) for e in (before, after)]

    def commands(ep):
        return [
            (r["frame"], r["tool"], r["params"], r["image_sha256"]) for r in ep.rows
        ]

    return dict(
        trial_rows=trial["cleared_rows"],
        installed_rows=repeat["cleared_rows"],
        decisions=repeat["decisions"],
        seed=repeat["seed"],
        same_all_controls_and_last_jpegs=commands(before) == commands(after),
        qualifies=not repeat["missing"]
        and repeat["decisions"] == 299
        and repeat["seed"] == trial["seed"]
        and repeat["cleared_rows"] >= trial["cleared_rows"],
    )


def selected_source(winner, ids):
    receipt = read(GATES / "selected.json")
    assert receipt["selected"] == ids[winner] and receipt["previous"] == ids["single"]
    assert receipt["role"] == winner and receipt["installed_repeat"] == read(
        GATES / "installed.json"
    )
    for key, file in (
        ("source_sha256", "practice-source.tar.gz"),
        ("plain_gate", "plain.json"),
        ("breakout_gate", "breakout.json"),
        ("four_game_gate", "stock.json"),
        ("suite_sha256", "selected-suite.txt"),
    ):
        assert sha256((GATES / file).read_bytes()).hexdigest() == receipt[key]
    for file in ("selected-suite.txt", "rebuilt-suite.txt"):
        log = (GATES / file).read_text()
        assert log.rstrip().endswith("OK") and "skipped=" not in log
    with TemporaryDirectory() as scratch:
        root = Path(scratch)
        with tarfile.open(GATES / "practice-source.tar.gz") as tar:
            tar.extractall(root, filter="data")
        book = root / "qualification.ipynb"
        subprocess.run(
            [sys.executable, str(root / "build_submission.py"), str(book)],
            cwd=root,
            check=True,
        )
        assert sha256(book.read_bytes()).hexdigest() == ids[winner]


def check():
    ids = read(HERE / "notebooks.json")
    screening = read(HERE / "results.json")
    winner = screening["selection"]["qualifying_candidate"]
    assert winner is not None
    assert (
        screening["plain_board"][winner]["controls_sha256"]
        != screening["plain_board"]["single"]["controls_sha256"]
    )
    status = {}
    for name, verify in (
        ("plain", plain),
        ("breakout", breakout),
        ("stock", circuit),
        ("installed", installed),
    ):
        value = verify(winner, ids)
        # The original flat-board scorer returns (row, column) tuples.
        assert json.loads(json.dumps(value)) == read(GATES / (name + ".json")), name
        status[name] = value["qualifies"]
        if not value["qualifies"]:
            break
    if status.get("installed"):
        selected_source(winner, ids)
    return status


if __name__ == "__main__":
    print(json.dumps(check(), indent=2))
