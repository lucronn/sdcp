"""Play both notebooks through one organizer install and check the first two games."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from statistics import median, quantiles
import subprocess
import sys

from build_trial import HERE, PARENT, read
from compare import install

DAY = "2035-11-24"
SALT = "maze-one-pass-2035"


def check(root, role, pin, day=DAY, salt=SALT):
    receipt = read(root / "practice.json")
    native, = read(root / "gga_run_details.json")["per_game_results"]
    rows = [json.loads(line) for line in (root / "turns.jsonl").read_text().splitlines()]
    if (receipt["notebook_sha256"] != pin["notebook"] or receipt["source_sha256"] != pin["agent"]
            or receipt["practice_date"] != day or receipt["practice_seed_salt"] != salt):
        raise ValueError(f"Unexpected {role} setup")
    acknowledged = 0
    for before, now in zip(rows, rows[1:]):
        ack = now["previous"]
        if (ack.get("ok") and ack["frame"] == now["frame"] and ack.get("tool") == before["tool"]
                and not any(ack.get(k) for k in ("error", "notice", "refused", "dropped", "replaced"))
                and before["frame"] < ack["run_frame"] <= ack["received_frame"] <= now["frame"]):
            acknowledged += 1
    times = [r["relay_ms"] for r in rows]
    frames = [r["frame"] for r in rows]
    valid = (native["status"] == "ok" and receipt["game_s"] == 30 and receipt["wall_capped_s"] is None
             and not any(receipt[k] for k in ("agent_errors", "refused", "dropped"))
             and not native["render_stats"]["input_timeouts"] and native["picture_stats"]["drawn"] == 600
             and frames == list(range(4, 600, 4)) and acknowledged == 148
             and all(len(r["image_sha256"]) == 64 for r in rows))
    peak = receipt["displayed_peak"]
    if peak is not None:
        photo = sha256((root / "best.jpg").read_bytes()).hexdigest()
        valid = valid and any(r["frame"] == peak["frame"] and photo == r["image_sha256"] for r in rows)
    return dict(clean=valid, seed=receipt["seed"], notebook=pin["notebook"], turns=len(rows),
                acknowledgments=acknowledged, peak=peak, score_row=receipt["gateway_row"],
                median_ms=median(times), p95_ms=quantiles(times, n=100, method="inclusive")[94],
                ledger=sha256((root / "turns.jsonl").read_bytes()).hexdigest()), {r["frame"]: r for r in rows}


def compare(root, *, parent=PARENT, study=HERE, day=DAY, salt=SALT):
    selected, a = check(root / "selected", "selected", read(parent / "package.json"), day, salt)
    trial, b = check(root / "trial", "trial", read(study / "package.json"), day, salt)
    common = a.keys() & b.keys()
    fields = dict(pictures=["image_sha256"], actions=["tool", "params"], hud=["hud"],
                  tiles=["maze_tiles", "maze_scene", "terrain_corrections"])
    matched = {name: sum(all(a[i].get(k) == b[i].get(k) for k in keys) for i in common)
               for name, keys in fields.items()}
    timing = sum(a[i]["previous"].get("run_frame") == b[i]["previous"].get("run_frame")
                 for i in common if a[i]["previous"] and b[i]["previous"])
    passed = (selected["clean"] and trial["clean"] and selected["seed"] == trial["seed"]
              and all(n == 149 for n in matched.values()) and selected["peak"] is not None
              and selected["peak"] == trial["peak"])
    return dict(selected=selected, trial=trial, matching_turns=matched, same_execution_frame=timing,
                passed=passed)


def play(root, kit, source, book, trial, *, parent=PARENT, study=HERE, day=DAY, salt=SALT):
    evidence = root / "evidence"
    evidence.mkdir()
    for role, path in (("selected", book), ("trial", trial / "sdcp-contest.ipynb")):
        command = [sys.executable, "-Bu", source / "practice_notebook.py", path, evidence / role,
                   "--official", kit, "--games", "blarglike", "--minutes", ".5", "--practice-date", day,
                   "--practice-seed-salt", salt, "--hash-frames", "--maze-motion"]
        with (root / (role + ".log")).open("x") as log:
            subprocess.run(command, stdout=log, stderr=subprocess.STDOUT, check=True)
    result = compare(evidence, parent=parent, study=study, day=day, salt=salt)
    (evidence / "summary.json").write_text(json.dumps(result, indent=2) + "\n")
    print(result, flush=True)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("directory", type=Path)
    cli.add_argument("--local", nargs=4, type=Path, metavar=("KIT", "SOURCE", "BOOK", "TRIAL"))
    options = cli.parse_args()
    work = options.directory.resolve()
    work.mkdir(parents=True)
    paths = [p.resolve() for p in options.local] if options.local else install(work)
    play(work, *paths)
