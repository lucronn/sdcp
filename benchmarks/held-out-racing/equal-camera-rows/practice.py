"""Replay the four public starters and check both fresh Off Line games."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import subprocess
import sys
import tarfile

HERE = Path(__file__).resolve().parent
BENCH = HERE.parents[1]
BASE = BENCH / "odd-color-tiles/faint-colors"
DATE = "2033-09-14"
SALT = "public-race-equal-rows-v1"


def read(path):
    return json.loads(path.read_bytes())


def starters(camera, selected, trial, kit, source, output):
    sys.path.insert(0, str(BASE))
    check = run_path(str(BASE/"public_replay.py"))["compare"]
    return check(camera, selected, trial, kit, source, output, packages=(BASE, HERE))


def play(root, selected, trial, kit, source):
    recorder = BENCH/"unfamiliar-paddle/play.py"
    for role, book in (("trial", trial), ("selected", selected)):
        name = "fresh-"+role
        cmd = [sys.executable, "-B", recorder, source, kit, book, root/name, "off_line", "--minutes", ".5",
               "--day", DATE, "--seed-salt", SALT, "--published"]
        if role == "selected":
            cmd.extend(["--reuse-camera", root/"fresh-trial/pictures"])
        with (root/(name+".log")).open("x") as log:
            subprocess.run(cmd, stdout=log, stderr=subprocess.STDOUT, check=True)
    subprocess.run([sys.executable, "-B", BENCH/"unfamiliar-paddle/camera_replay.py", root/"fresh-trial",
                    selected, root/"fresh-check", "--official", kit, "--practice-source", source], check=True)


def fresh(root):
    traces = {}
    result = {}
    for name, package in (("selected", BASE), ("trial", HERE)):
        folder = root/("fresh-"+name)
        game = read(folder/"practice.json")
        official, = read(folder/"gga_run_details.json")["per_game_results"]
        rows = [json.loads(line) for line in (folder/"turns.jsonl").read_bytes().splitlines()]
        assert official["status"] == "ok" and official["steps"] == game["steps"] == len(rows)
        assert game["practice_date"] == DATE and game["practice_seed_salt"] == SALT
        assert game["notebook_sha256"] == read(package/"package.json")["notebook"]
        score = game["practice_score"]
        picture = folder/score["picture"]["image"]
        assert sha256(picture.read_bytes()).hexdigest() == score["picture"]["sha256"]
        assert game["racing"]["best_visible"] == score["value"]
        result[name] = {"notebook": game["notebook_sha256"], "decisions": len(rows),
                        "missed_decisions": game["decision_grid"]["unobserved_points"],
                        "confirmed_receipts": sum(r["previous"].get("ok") is True for r in rows),
                        "agent_errors": game["agent_errors"], "refused": game["refused"], "dropped": game["dropped"],
                        "score": score, "organizer_raw_score": game["raw_score"], "organizer_output": game["gateway_row"]}
        traces[name] = {row["frame"]: row for row in rows}
    common = sorted(traces["selected"].keys() & traces["trial"].keys())
    result["common_decision_frames"] = len(common)
    result["same_pictures"] = sum(traces["selected"][f]["image_sha256"] == traces["trial"][f]["image_sha256"] for f in common)
    result["same_actions"] = sum(all(traces["selected"][f][k] == traces["trial"][f][k] for k in ("tool", "params")) for f in common)
    replay = read(root/"fresh-check/comparison.json")
    assert replay["notebook"] == result["selected"]["notebook"]
    result["selected_on_trial_recording"] = {k: replay[k] for k in ("status", "verified_requests", "matching_controls", "first_difference")}
    return result


def pack(root, archive):
    # Include history-only images from missed decisions as well as the recent strip.
    with tarfile.open(archive, "x:gz", compresslevel=3) as out:
        for role in ("trial","selected"):
            folder = root/("fresh-"+role)
            names = ["practice.json","pictures.json","turns.jsonl","camera-requests.jsonl",
                     "gga_run_details.json","submission.parquet","race-peak.jpg","pictures"]
            for name in names:
                path = folder/name
                out.add(path, str(Path(folder.name)/name))
        out.add(root/"fresh-check/comparison.json", "fresh-check/comparison.json")
        out.add(root/"fresh-check/comparisons.jsonl", "fresh-check/comparisons.jsonl")


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("mode", choices=("starters", "play", "fresh", "pack"))
    cli.add_argument("paths", type=lambda p: Path(p).resolve(), nargs="+")
    args = cli.parse_args()
    value = globals()[args.mode](*args.paths)
    if value is not None:
        print(json.dumps(value, indent=2))
