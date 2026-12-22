"""Compare complete contest decisions on the two original public game cameras."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import platform
from statistics import median
import subprocess
import sys
from tempfile import TemporaryDirectory
import tarfile
from time import thread_time_ns


HERE = Path(__file__).resolve().parent
CAMERAS = {
    "breakout": (HERE.parent / "paddle-walls/command-clock/A-trial", "game.tar.xz"),
    "falling_blocks": (HERE.parent / "blocks-trial", "game.tar.gz"),
}
BOOKS = {
    "release": "191f99072b60ac861e339a7dc93e1c97eda0ba595349c4ac917c12d43e95cdc3",
    "candidate": "5c8fe3fe4934b15d4c2f92e00ce37821366c1eadd72560b593e1a3b2c217aaf9",
}


def measure(camera, name):
    from agent import Agent
    from gga.protocol import Observation

    folder, filename = camera
    path = folder / filename
    receipt = json.loads((folder / "gateway.json").read_bytes())
    file_hash = sha256(path.read_bytes()).hexdigest()
    assert file_hash == receipt["archive_sha256"]
    with tarfile.open(path, "r|*") as archive:
        files = {m.name: archive.extractfile(m).read() for m in archive if m.isfile()}
    packets = json.loads(files["pictures.json"])
    turns = [json.loads(line) for line in files["turns.jsonl"].splitlines()]
    practice = json.loads(files["practice.json"])
    images = {Path(k).stem: v for k, v in files.items() if k.startswith("pictures/")}
    assert all(sha256(v).hexdigest() == k for k, v in images.items())
    assert len(turns) == receipt["steps"]
    player = Agent()
    total = 0
    choices = []
    historical_matches = 0
    first_difference = None
    for packet, turn in zip(packets, turns, strict=True):
        assert packet["image"] == turn["image_sha256"] and packet["frame"] == turn["frame"]
        if packet["info"]:
            info = packet["info"]
        seconds = packet["seconds"]
        obs = Observation(image=images[packet["image"]], frame=turn["frame"], elapsed_s=seconds,
                          info={**info, "remaining_s": practice["game_s"] - seconds},
                          held=packet["held"], last_action=turn["previous"],
                          frames=[(t, images[k]) for t, k in packet["recent"]])
        start = thread_time_ns()
        action = player.step(obs, None)
        total += thread_time_ns() - start
        choice = [action.tool, action.params]
        choices.append(choice)
        if choice == [turn["tool"], turn["params"]]:
            historical_matches += 1
        elif first_difference is None:
            first_difference = turn["frame"]
    assert getattr(player.unfamiliar, {"breakout": "paddle", "falling_blocks": "blocks"}[name])
    return {"cpu_ms": total / 1e6, "controls": sha256(json.dumps(choices, sort_keys=True).encode()).hexdigest(),
            "delivered_turns": len(turns), "historical_controls_matched": historical_matches,
            "first_historical_difference_frame": first_difference, "camera_sha256": file_hash}


def compare(release, candidate, kit):
    from PIL import __version__ as pillow_version

    sources = {"release": release, "candidate": candidate}
    with TemporaryDirectory() as tmp:
        book = Path(tmp) / "contest.ipynb"
        for role, source in sources.items():
            subprocess.run([sys.executable, "build_submission.py", book], cwd=source, check=True)
            assert sha256(book.read_bytes()).hexdigest() == BOOKS[role]
    samples = {name: {"release": [], "candidate": []} for name in CAMERAS}
    for pair in range(5):
        for role in (("release", "candidate") if pair % 2 == 0 else ("candidate", "release")):
            raw = subprocess.check_output([sys.executable, __file__, "--worker", sources[role], kit])
            for name, entry in json.loads(raw).items():
                samples[name][role].append(entry)
    games = {}
    for name, roles in samples.items():
        controls = {s["controls"] for values in roles.values() for s in values}
        assert len(controls) == 1, f"Different actions in {name}"
        times = {role: median([s["cpu_ms"] for s in values]) for role, values in roles.items()}
        reduction = 1 - times["candidate"] / times["release"]
        games[name] = {"median_total_cpu_ms": times, "reduction": reduction, "met_15_percent": reduction >= 0.15,
                       "identical_controls": True, "runs": roles}
    return {"platform": platform.platform(), "python": platform.python_version(), "pillow": pillow_version,
            "notebooks": BOOKS, "games": games, "passed": all(g["met_15_percent"] for g in games.values())}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("kit", type=Path)
    parser.add_argument("--candidate", type=Path)
    parser.add_argument("--worker", action="store_true")
    args = parser.parse_args()
    if args.worker:
        sys.path[:0] = [str(args.source.resolve()), str(args.kit.resolve())]
        print(json.dumps({k: measure(v, k) for k, v in CAMERAS.items()}))
    else:
        print(json.dumps(compare(args.source.resolve(), args.candidate.resolve(), args.kit.resolve()), indent=2))
