"""Replay five original Linux episodes until the first differing control for each."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import tarfile
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent


def compare(source, kit, cameras, role):
    ids = json.loads((HERE / "builds.json").read_bytes())
    with TemporaryDirectory() as folder:
        built = Path(folder) / "contest.ipynb"
        subprocess.run([sys.executable, "build_submission.py", built], cwd=source, check=True)
        assert sha256(built.read_bytes()).hexdigest() == ids[role]["notebook"]
    sys.path[:0] = [str(source), str(kit)]
    from agent import Agent
    from gga.protocol import Observation

    results = {}
    for case in "abcde":
        root = cameras / case / "trial"
        camera = root / "game.tar.gz"
        receipt = json.loads((root / "gateway.json").read_bytes())
        assert receipt["notebook"] == ids["release"]["notebook"]
        assert sha256(camera.read_bytes()).hexdigest() == receipt["archive_sha256"]
        with tarfile.open(camera) as archive:
            turns = [json.loads(line) for line in archive.extractfile("turns.jsonl")]
            packets = json.load(archive.extractfile("pictures.json"))
            practice = json.load(archive.extractfile("practice.json"))
            assert practice["notebook_sha256"] == ids["release"]["notebook"]
            pictures = {}
            for packet in packets:
                for _, key in packet["recent"]:
                    if key not in pictures:
                        data = archive.extractfile(f"pictures/{key}.jpg").read()
                        assert sha256(data).hexdigest() == key
                        pictures[key] = data
        assert len(packets) == len(turns) == 299
        player = Agent()
        matched = 0
        difference = None
        for packet, turn in zip(packets, turns, strict=True):
            assert packet["frame"] == turn["frame"] and packet["image"] == turn["image_sha256"]
            if packet["info"]:
                info = packet["info"]
            seconds = packet["seconds"]
            observation = Observation(
                image=pictures[packet["image"]], elapsed_s=seconds,
                info={**info, "remaining_s": practice["game_s"] - seconds},
                frames=[(t, pictures[key]) for t, key in packet["recent"]],
                held=packet["held"], last_action=turn["previous"], frame=packet["frame"]
            )
            chosen = player.step(observation, None)
            if (chosen.tool, chosen.params) != (turn["tool"], turn["params"]):
                difference = {"frame": turn["frame"], "seconds": seconds, "picture": packet["image"],
                              "original": [turn["tool"], turn["params"]], "observed": [chosen.tool, chosen.params]}
                break
            matched += 1
        results[case] = {"camera_sha256": receipt["archive_sha256"], "matched": matched, "first_difference": difference}
    return {"source_notebook": ids[role]["notebook"], "boards": results}


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("source", "kit", "cameras"):
        cli.add_argument(name, type=Path)
    cli.add_argument("role", choices=("release", "trial"))
    args = cli.parse_args()
    print(json.dumps(compare(args.source.resolve(), args.kit.resolve(), args.cameras.resolve(), args.role), indent=2))
