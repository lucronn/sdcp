"""Check the fresh practice receipt against the terminal pictures and all native replies."""
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "queued-refill"))
from audit_game import check_receipt, read


def prepare_reader(reader):
    tested = read(HERE / "scores/tested.json")
    patch = HERE / "race-finish.patch"
    assert sha256(patch.read_bytes()).hexdigest() == tested["patch"]
    subprocess.run(["patch", "-p1", "-i", patch], cwd=reader, check=True)
    assert sha256((reader / "practice_notebook.py").read_bytes()).hexdigest() == tested["practice_notebook.py"]


def play(root):
    """Use the verified practice reader with the notebook from the original crash."""
    bench = HERE.parents[1]
    stage = run_path(str(bench / "submission-output/public-roster/hosted-linux/prepare.py"))
    pins = read(bench / "odd-color-tiles/faint-colors/package.json")
    stage["stage"](root, notebook_release=dict(pins, release="faint-piece-colors"))
    reader = root / "source"
    prepare_reader(reader)
    trial = root / "trial.ipynb"
    digest = read(HERE / "scores/crash.json")["games"]["trial"]["notebook"]
    url = "https://github.com/lucronn/sdcp/releases/download/reserve-racing-step/sdcp-contest.ipynb"
    trial.write_bytes(stage["verified"](stage["fetch"](url), digest, trial.name))
    kit, game = root / "kit", root / "game"
    subprocess.run([sys.executable, "-B", reader / "practice_notebook.py", trial, game,
                    "--official", kit, "--game", "off_line", "--minutes", "5.6",
                    "--practice-date", "2026-12-27", "--racing-course-seed", "1758902611",
                    "--hash-frames", "--reuse-tool-catalog"], check=True)
    report = check(game, reader, kit)
    (root / "check.json").write_text(json.dumps(report, indent=2) + "\n")
    assert report["clean_clock"] and report["peak_between_decisions"]
    return report


def check(root, reader, kit):
    reference = read(HERE.parent / "one-step-in-reserve/results/crash/trial-off_line.json")
    expected_photo = read(HERE / "scores/crash.json")["games"]["trial"]["recovered"]
    return compare_finish(root, reader, kit, reference, expected_photo)


def compare_finish(root, reader, kit, reference, expected_photo):
    sys.path[:0] = [str(reader), str(kit)]
    from agent import track_image
    from practice_notebook import racing_samples
    from race_score import read_race_score, summarize_races

    record = read(root / "practice.json")
    native, = read(root / "gga_run_details.json")["per_game_results"]
    rows = [json.loads(row) for row in (root / "turns.jsonl").read_bytes().splitlines()]
    assert record["notebook_sha256"] == reference["notebook"]
    assert sha256((reader / "practice_notebook.py").read_bytes()).hexdigest() == read(
        HERE / "scores/tested.json")["practice_notebook.py"]
    assert native["game_id"] == "off_line" and native["status"] == "ok"
    assert record["practice_racing_layout"] == reference["race"]["course"]
    assert record["racing_opening"]["layout_sha256"] == reference["race"]["opening"]
    assert record["practice_date"] == reference["day"] and record["seed"] == reference["seed"]
    assert record["game_s"] == native["elapsed_s"] == 336
    assert record["wall_capped_s"] is None
    assert record["steps"] == native["steps"] == len(rows)
    cadence = native["cadence_stats"]
    expected = range(4, round(record["game_s"] * 20), 4)
    receipts = sum(check_receipt(prev, row) for prev, row in zip(rows, rows[1:]))
    clean = (
        [row["frame"] for row in rows] == list(expected)
        and len(rows) == cadence["replies"] and receipts == len(rows) - 1
        and not any(record[k] for k in ("dropped", "refused", "agent_errors"))
        and not any(cadence[k] for k in ("dropped", "replaced", "refused", "relaunches", "reloads"))
        and native["render_stats"]["input_timeouts"] == 0
    )

    reading = record["practice_score"]
    photo = reading["picture"]
    jpeg = (root / photo["image"]).read_bytes()
    assert sha256(jpeg).hexdigest() == photo["sha256"]
    assert read_race_score(track_image(jpeg)) == (photo["screen"], photo["score"])
    assert summarize_races(racing_samples(rows)) == record["racing"]
    old = summarize_races((row["frame"], row["race_screen"], row["race_score"]) for row in rows)
    transitions = []
    for row in rows:
        if "race_finish" in row:
            transitions.append({k: row[k] for k in ("frame", "race_screen", "race_score", "race_finish")})
    pictured = any(item["image_sha256"] == photo["sha256"] and item["frame"] == photo["frame"]
                   for transition in transitions for item in transition["race_finish"])
    return dict(notebook=record["notebook_sha256"], reader=sha256((reader/"practice_notebook.py").read_bytes()).hexdigest(),
                date=record["practice_date"], course=record["practice_racing_layout"]["seed"],
                seconds=record["game_s"], clean_clock=clean, expected_decisions=len(expected),
                decisions=len(rows), receipts=receipts, input_timeouts=native["render_stats"]["input_timeouts"],
                opening=record["racing_opening"]["layout_sha256"], original_rule=old,
                revised=record["racing"], peak=photo, transitions=transitions, peak_between_decisions=pictured,
                same_peak_as_archive=photo == expected_photo)


if __name__ == "__main__":
    if sys.argv[1] == "--play":
        result = play(Path(sys.argv[2]).resolve())
    else:
        result = check(*(Path(p).resolve() for p in sys.argv[1:]))
    print(json.dumps(result, indent=2))
