"""Replay the two original April runs and record the robot labels behind their first different dig."""
import argparse
from copy import copy
from hashlib import sha256
import json
from pathlib import Path, PurePosixPath
import subprocess
import sys
import tarfile
from types import SimpleNamespace
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent.parent / "sampled-block-votes"))
from benchmark import installed, new_player


def read_archive(archive):
    pin = json.loads((HERE.parent / "archives.json").read_bytes())["files"][archive.name]
    if sha256(archive.read_bytes()).hexdigest() != pin["sha256"]:
        raise ValueError("Unexpected organizer game archive")
    metadata, photos = {}, {}
    with subprocess.Popen(["zstd", "-dc", archive], stdout=subprocess.PIPE) as process:
        with tarfile.open(fileobj=process.stdout, mode="r|") as tar:
            for item in tar:
                path = PurePosixPath(item.name)
                if len(path.parts) == 2 and path.name in ("turns.jsonl", "pictures.json", "practice.json"):
                    metadata[path.parts] = tar.extractfile(item).read()
                if len(path.parts) == 3 and path.parts[1] == "pictures" and item.isfile():
                    data = tar.extractfile(item).read()
                    if sha256(data).hexdigest() != path.stem:
                        raise ValueError("Original picture differs from its recorded digest")
                    photos[path.stem] = data
        if process.wait():
            raise ValueError("Could not decompress the organizer games")
    return metadata, photos


def trace(role, folder, metadata, photos, first_different, targets, crop_dir=None):
    game = json.loads(metadata[role, "practice.json"])
    assert sha256((folder.parent / "sdcp-contest.ipynb").read_bytes()).hexdigest() == game["notebook_sha256"]
    camera = json.loads(metadata[role, "pictures.json"])
    turns = [json.loads(line) for line in metadata[role, "turns.jsonl"].splitlines()]
    assert len(camera) == len(turns) == game["steps"] == 449
    info = camera[0]["info"]
    module = installed(folder, "original_april_" + role)
    player = new_player(module)
    cave = player.cave
    labels = []
    nearby = []
    final = None
    original_role = module.cave_role
    original_choice = cave.choose_block

    def read_role(view, point):
        label = original_role(view, point)
        if point in targets and obs.frame <= first_different:
            row = dict(frame=obs.frame, point=point, label=label, photo=camera_row["image"])
            labels.append(row)
            if crop_dir:
                (crop_dir / f"{role}-{obs.frame}.jpg").write_bytes(obs.image)
        return label

    def choose(tiles, now, energy):
        nonlocal final
        if obs.frame == first_different:
            choices = []
            for point in targets:
                tile = tiles.get(point)
                isolated = copy(cave)
                isolated.stalled = cave.stalled.copy()
                rank = module.CaveManager.choose_block(isolated, {point:tile}, now, energy) if tile else None
                choices.append(dict(point=point, tile=tile, robot_read=cave.robots.get(point),
                                    rank=round(rank[0], 4) if rank else None))
            final = dict(frame=obs.frame, photo=camera_row["image"], core=cave.core,
                         inventory=cave.hud_balances, counts=dict(cave.counts), alternatives=choices)
        return original_choice(tiles, now, energy)

    with patch.object(module, "cave_role", read_role), patch.object(cave, "choose_block", choose):
        for turn, camera_row in zip(turns, camera, strict=True):
            frame = turn["frame"]
            assert frame == camera_row["frame"] and turn["image_sha256"] == camera_row["image"]
            obs = SimpleNamespace(frame=frame, elapsed_s=turn["seconds"], held=camera_row["held"],
                                  info={**info, "remaining_s":game["game_s"]-camera_row["seconds"]},
                                  image=photos[camera_row["image"]], last_action=turn["previous"],
                                  frames=[(t, photos[key]) for t, key in camera_row["recent"]])
            if 400 <= frame <= 492:
                if crop_dir:
                    (crop_dir / f"{role}-game-{frame}.jpg").write_bytes(obs.image)
                tile_readings = []
                for x, y in targets:
                    image = module.cave_image(obs.image, bands=True, requested=((y-6, y+7),))
                    tile = image.crop((x-6, y-6, x+7, y+7))
                    tile_readings.append(module.cave_tile(tile.load(), 6, 6))
                nearby.append(dict(frame=frame, photo=camera_row["image"], tiles=tile_readings,
                                   tool=turn["tool"], params=turn["params"]))
            move = player.step(obs, [])
            assert (move.tool, move.params) == (turn["tool"], turn["params"])
            if frame == first_different:
                assert final is not None and turn["tool"] == "click"
                final["chosen"] = turn["dig_click"]["point"]
    return dict(reproduced_controls=len(turns), robot_reads=labels, decision=final, pictured_tiles=nearby)


def run(archive, selected, trial, kit, crops):
    sys.path[:0] = [str(selected), str(kit)]
    orders = json.loads((HERE.parent / "mac-april-orders.json").read_bytes())
    first, second = next((a, b) for a, b in zip(*(orders[k]["dig_clicks_between_payments"]
                         for k in ("selected", "trial"))) if a["point"] != b["point"])
    assert first["kind"] == second["kind"] == "robot"
    targets = [tuple(row["point"]) for row in (first, second)]
    metadata, photos = read_archive(archive)
    if crops:
        crops.mkdir(parents=True, exist_ok=True)
    return {role:trace(role, folder, metadata, photos, row["frame"], targets, crops)
            for role, folder, row in (("selected",selected,first), ("trial",trial,second))}


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ("archive", "selected", "trial", "kit"):
        cli.add_argument(name, type=Path)
    cli.add_argument("--pictures", type=Path)
    args = cli.parse_args()
    print(json.dumps(run(args.archive, args.selected, args.trial, args.kit, args.pictures), indent=2))
