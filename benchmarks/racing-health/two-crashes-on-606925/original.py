"""Rebuild the selected racer's moves and both crash approaches from the original road cameras."""
from argparse import ArgumentParser
from functools import lru_cache
from hashlib import file_digest, sha256
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent
HEALTH = HERE.parent
sys.path.insert(0, str(HEALTH / "visible-cap"))
from race_packets import CATALOG, restore
sys.path.insert(0, str(HEALTH / "visible-lookahead"))
from race_archives import unpack_archive


def read(path):
    return json.loads(path.read_bytes())


def rows(path):
    return [json.loads(line) for line in path.read_bytes().splitlines()]


def digest(path):
    with path.open("rb") as source:
        return file_digest(source, "sha256").hexdigest()


def camera(race, *, crash_windows):
    import agent
    from race_score import read_race_score

    player = agent.Agent()
    turns = rows(race / "turns.jsonl")
    packets = rows(race / "packets.jsonl")
    if [t["frame"] for t in turns] != list(range(4, 2400, 4)):
        raise ValueError("Incomplete original decision clock")
    catalog = None
    pictures = {}
    approach = {}
    mismatches = []

    @lru_cache(maxsize=64)
    def photo(key):
        raw = (race / "pictures" / (key + ".jpg")).read_bytes()
        if sha256(raw).hexdigest() != key:
            raise ValueError("Damaged camera image")
        return raw

    for turn, packet in zip(turns, packets, strict=True):
        frame = turn["frame"]
        if packet["frame"] != frame or turn["image_sha256"] != packet["image"]:
            raise ValueError("Camera and accepted turn differ")
        catalog = packet.get(CATALOG, catalog)
        obs = SimpleNamespace(**restore(packet, catalog, photo))
        actual = player.step(obs, catalog)
        if [actual.tool, actual.params] != [turn["tool"], turn["params"]]:
            mismatches.append(frame)
        for seconds, key in packet["frames"]:
            tick = round(seconds * 20)
            if pictures.setdefault(tick, key) != key:
                raise ValueError("Contradictory game camera")
            if not any(crash - 28 <= tick <= crash + 1 for crash in crash_windows):
                continue
            board = agent.track_image(photo(key))
            colors = agent.race_colors(board)
            car = agent.track_player(colors.car, colors.filled)
            scene, score = read_race_score(board)
            approach[tick] = {
                "image": key, "scene": scene, "score": score, "car": list(car) if car else None,
                "orange": [list(box) for box in agent.road_marks(colors.hazards)],
                "blue": [list(box) for box in agent.road_marks(colors.pickups)],
                "stripe": agent.scoring_stripe_center(colors.line),
            }
    if set(pictures) != set(range(1, 2397)):
        raise ValueError("Missing scheduled pictures")
    return {"turns": len(turns), "camera_frames": len(pictures), "mismatching_frames": mismatches,
            "approach": {str(k): v for k,v in sorted(approach.items())}}


def reconstruct(assets, source, kit):
    sys.path[:0] = [str(source), str(kit)]
    import agent
    release = read(HERE / "release.json")
    if digest(Path(agent.__file__)) != release["agent"]:
        raise ValueError("Different selected participant source")
    previous = HEALTH / "before-the-descent"
    manifest = read(previous / "archives.json")["groups"]["roads"]
    result = {"selected_notebook": release["notebook"], "roads": {}}
    for road, crashes in (("width05", [1108, 2087]), ("width06", [])):
        entry = manifest[road]
        with TemporaryDirectory() as temp:
            out = Path(temp) / road
            unpack_archive(entry, assets / entry["asset"], out)
            race = out / (road + "-trial")
            audit = read(out / "trial-audit.json")
            if (not audit["complete"] or audit["crash_frames"] != crashes
                    or audit["book"] != read(previous / "builds.json")["trial"]["notebook"]):
                raise ValueError("Unexpected original game")
            measured = camera(race, crash_windows=crashes)
            result["roads"][road] = dict(seed=read(race / "practice.json")["practice_racing_layout"]["seed"],
                                        archive=entry["sha256"], original_notebook=audit["book"], **measured)
    return result


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("assets", "source", "kit"):
        cli.add_argument(name,type=Path)
    args = cli.parse_args()
    print(json.dumps(reconstruct(args.assets.resolve(), args.source.resolve(), args.kit.resolve()), indent=2, allow_nan=False))
