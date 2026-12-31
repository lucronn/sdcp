"""Identify and stage the released organizer and the registered practice games."""

import argparse
import csv
from datetime import date
import hashlib
import json
from pathlib import Path
import shutil
from zlib import crc32


HERE = Path(__file__).resolve().parent
SAMPLES = ("asteroid_capitalist", "blarglike", "cavebots", "off_line")
SUBSTITUTES = (
    "vector_rocks", "falling_blocks", "fair_mines", "tower_guard", "sunset_racer", "paddle_duel",
    "ember_courier", "echo_vault", "orchard_keeper", "lantern_cave", "ledge_runner", "moth_watch",
)
SALT = "sdcp-local-judge-20261231"
DAY = date(2026, 12, 31)
GYM_VERSION = "abishek9324/gga-game-gym/3"
SDK_COMMIT = "5069720c6bd5b522081fedc2257be4952b14ae92"
CAMERA_FILES = (
    "practice_notebook.py", "practice_grid.py", "practice_scores.py", "practice_references.py",
    "practice_hud.py", "practice_maze_picture.py", "race_score.py", "race_digits.py", "read_cave_result.py",
    "cave_practice.py", "cave_practice_digits.py", "cave_excavation.py", "dungeon_attempts.py",
    "dungeon_feedback.py", "dungeon_movement.py", "frame_response.py", "agent.py", "jpeg_rows.py",
    "jpeg_rows.c", "race_resize.c", "mask_windows.py", "mask_windows.c",
)


def read(path):
    return json.loads(path.read_bytes())


def save(path, value):
    with path.open("x") as stream:
        json.dump(value, stream, indent=2, allow_nan=False)
        stream.write("\n")


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def seed(game, salt=SALT):
    return crc32(f"{salt}:{game}".encode())


def camera_sources(directory):
    return {name: digest(directory / name) for name in CAMERA_FILES}


def kit_identity(kit):
    kit = kit.resolve()
    provenance = read(kit / "dataset_provenance.json")
    if (provenance["harness_commit"] != SDK_COMMIT or provenance["harness_dirty"]
            or sorted(provenance["sample_games"]) != list(SAMPLES)):
        raise ValueError("The participant dataset differs from the registered release")
    runtime = [kit / name for name in ("games.json", "assets.sha256", "dataset_provenance.json")]
    for name in ("gga", "kaggle_evaluation"):
        runtime.extend(p for p in (kit / name).rglob("*") if p.is_file() and "__pycache__" not in p.parts)
    assets = {}
    root = (kit / "assets").resolve()
    for line in (kit / "assets.sha256").read_text().splitlines():
        checksum, name = line.split(maxsplit=1)
        path = (root / name).resolve()
        if not path.is_relative_to(root) or name in assets or digest(path) != checksum:
            raise ValueError(f"Invalid organizer asset {name}")
        assets[name] = checksum
    if not assets:
        raise ValueError("Empty participant asset manifest")
    return {"commit": SDK_COMMIT, "asset_count": len(assets),
            "files": {str(p.relative_to(kit)): digest(p) for p in sorted(runtime)}}


def gym_identity(gym):
    gym = gym.resolve()
    registry = read(gym / "games_gym.json")
    readers = read(gym / "readers.json")
    with (gym / "scores_10min.csv").open(newline="") as stream:
        scores = [row for row in csv.DictReader(stream) if row["agent"] == "scripted"]
    metadata = ("games_gym.json", "games.csv", "readers.json", "scores_10min.csv", "provenance.json")
    files = {name: digest(gym / name) for name in metadata}
    for name in SUBSTITUTES:
        game = registry["games"][name]
        reference, = [float(row["score"]) for row in scores if row["game"] == name]
        if reference <= 0 or reference != game["scoring"]["reference"]:
            raise ValueError(f"{name}: ten-minute reference mismatch")
        entry = (gym / "games" / game["entry"]).resolve()
        if not entry.is_relative_to((gym / "games").resolve()) or not entry.is_file():
            raise ValueError(f"{name}: game entry missing")
        hook = (gym / "games" / readers[name]["path"]).resolve()
        if not hook.is_relative_to(entry.parent) or digest(hook) != readers[name]["sha256"]:
            raise ValueError(f"{name}: referee and source differ")
        for p in sorted(entry.parent.rglob("*")):
            if p.is_file():
                files[str(p.relative_to(gym))] = digest(p)
    return {"dataset": GYM_VERSION, "files": files}


def registration(kit, gym):
    sample = read(kit / "games.json")
    if sorted(sample["games"]) != list(SAMPLES) or sample["default_minutes"] != 10:
        raise ValueError("Unexpected published schedule")
    gym_games = read(gym / "games_gym.json")["games"]
    games = dict(sample["games"])
    for name in SUBSTITUTES:
        games[name] = dict(gym_games[name], split="public", published=False)
    specs = dict(sample, games=games)
    return {"organizer": kit_identity(kit), "gym": gym_identity(gym), "registry": specs,
            "practice_date": DAY.isoformat(), "salt": SALT,
            "seeds": {name: seed(name) for name in games},
            "reference_seconds": 600, "public_games": list(SAMPLES), "substitutes": list(SUBSTITUTES)}


def verify_kit(kit, lock):
    if kit_identity(kit) != lock["organizer"]:
        raise ValueError("The local SDK or its asset manifest differs from the registered organizer")


def copy_sdk(kit, destination):
    for name in ("gga", "kaggle_evaluation"):
        shutil.copytree(kit / name, destination / name, ignore=shutil.ignore_patterns("__pycache__"))


def stage(kit, gym, destination, lock):
    if registration(kit, gym) != lock:
        raise ValueError("Practice schedule, sources, or references differ from the registration")
    copy_sdk(kit, destination)
    # Stage only declared assets. Test referees and the mounted games live with the gateway.
    for line in (kit / "assets.sha256").read_text().splitlines():
        _, name = line.split(maxsplit=1)
        target = destination / "assets" / name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(kit / "assets" / name, target)
    for name in lock["gym"]["files"]:
        if name.startswith("games/"):
            target = destination / "assets" / Path(name).relative_to("games")
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(gym / name, target)
    save(destination / "games.json", lock["registry"])


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for field in ("kit", "gym", "output"):
        cli.add_argument(field, type=Path)
    args = cli.parse_args()
    save(args.output, registration(args.kit.resolve(), args.gym.resolve()))
