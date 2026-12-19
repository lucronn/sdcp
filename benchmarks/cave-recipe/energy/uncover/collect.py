"""Pack the original observations around missing counters, recovery moves and verified outcomes."""

import argparse
import gzip
from hashlib import sha256
from io import BytesIO
import json
import os
from pathlib import Path
from runpy import run_path
import tarfile
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
PARK = {"x": 800, "y": 853}


def selected_frames(record):
    turns = record["turns"]
    indices = set()
    for i, (turn, step) in enumerate(zip(turns, record["policy"], strict=True)):
        if turn["cave_scene"] == "unknown":
            indices.update(range(max(0, i - 1), min(len(turns), i + 2)))
        if (
            turn["tool"] == "move"
            and turn["params"] == PARK
            and (step["before"] or {}).get("action") == "inspect site"
        ):
            indices.add(i)
            for j in range(i + 1, min(len(turns), i + 10)):
                indices.add(j)
                read = record["policy"][j]["balances"]
                if (read and read[-1] is not None and None not in read[-1]) or turns[j][
                    "tool"
                ] != "skip":
                    break
        if (
            turn.get("cave_card")
            or "cave_build_offer" in turn
            or "cave_build_spend" in turn
        ):
            indices.add(i)
    battle = [t for t in turns if t["cave_scene"] == "battle"]
    frames = {turns[i]["frame"] for i in indices}
    if battle:
        frames.update((battle[0]["frame"], battle[-1]["frame"]))
    best = record["practice"]["cave_survival"]["best_battle_hud_interval"]
    frames.update((best["start_frame"], best["end_frame"]))
    return frames


def collect(run, project, study, packer):
    games = study / "games"
    previous = set()
    if run.name == "mac-repeat":
        with tarfile.open(games / "mac-uncover-pictures.tar.xz", "r|xz") as tape:
            previous.update(member.name for member in tape)
    with TemporaryDirectory(dir=study) as directory:
        assets = Path(directory) / "pictures"
        staged = Path(directory) / "games"
        run_path(str(packer))["pack"](run, project, staged, assets)
        record = json.loads(
            gzip.decompress((staged / (run.name + ".json.gz")).read_bytes())
        )
        selected = selected_frames(record)
        wrote = set()
        reused = set()
        with tarfile.open(
            staged / (run.name + "-pictures.tar.xz"), "x:xz", preset=3
        ) as tape:
            for turn in record["turns"]:
                if turn["frame"] not in selected:
                    continue
                key = turn["image_sha256"]
                if key in wrote or key in reused:
                    continue
                name = key + ".jpg"
                paths = (
                    assets / name,
                    run / "opening" / f"{turn['frame']:05d}.jpg",
                    run / f"cave-result-{turn['frame']}.jpg",
                )
                path = next((p for p in paths if p.is_file()), None)
                if path is None:
                    continue
                payload = path.read_bytes()
                assert sha256(payload).hexdigest() == key
                if name in previous:
                    reused.add(key)
                    continue
                info = tarfile.TarInfo(name)
                info.size = len(payload)
                tape.addfile(info, BytesIO(payload))
                wrote.add(key)
        games.mkdir(exist_ok=True)
        for source in sorted(staged.iterdir()):
            target = games / source.name
            try:
                os.link(source, target)
            except FileExistsError:
                if target.read_bytes() != source.read_bytes():
                    raise ValueError(
                        f"Different evidence already exists at {target}"
                    ) from None
    print(
        run.name, len(wrote), "original JPEGs packed,", len(reused), "already archived"
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("run", type=Path)
    p.add_argument("project", type=Path)
    p.add_argument("--study", type=Path, default=HERE)
    p.add_argument(
        "--packer", type=Path, default=HERE.parents[2] / "cave-building-spend/pack.py"
    )
    args = p.parse_args()
    collect(args.run, args.project, args.study, args.packer)
