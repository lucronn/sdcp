"""Read confirmed Blarglike scores from a separate Mac practice recording."""

from argparse import ArgumentParser
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys

from PIL import Image

HERE = Path(__file__).resolve().parent


def score_panel(raw):
    with Image.open(BytesIO(raw)) as image:
        if image.size != (1600, 1000):
            raise ValueError(f"Unexpected picture size {image.size}")
        return image.crop((0, 0, 1600, 40)).convert("RGB")


def original_panels(folder):
    for path in sorted((folder / "decision-pictures").iterdir()):
        raw = path.read_bytes()
        checksum = sha256(raw).hexdigest()
        if checksum != path.stem:
            raise ValueError(f"Damaged picture {path.name}")
        yield checksum, score_panel(raw)


def read_panel(panel):
    from agent import dungeon_hud

    hud = dungeon_hud(panel)
    return hud if hud and hud["score"] == hud["floor"] * hud["nutrients"] else None


def read_camera(source, folder, endpoints, *, expected_crops=None, expected_notebook=None):
    sys.path.insert(0, str(source))
    pictures = {}
    for key, panel in original_panels(folder):
        if expected_crops is not None and sha256(panel.tobytes()).hexdigest() != expected_crops.get(key):
            raise ValueError(f"Original and compact score strip differ for {key}")
        pictures[key] = read_panel(panel)
    if expected_crops is not None and pictures.keys() != expected_crops.keys():
        raise ValueError("Compact recording differs from the original set of pictures")
    return read_timeline(source, folder, endpoints, pictures, expected_notebook=expected_notebook)


def read_timeline(source, folder, endpoints, pictures, *, expected_notebook=None):
    practice = json.loads((folder / "practice.json").read_bytes())
    release = json.loads((HERE.parents[1] / "first-person-maze/opening-bounds/stock-clock/inputs.json").read_bytes())
    assert practice["game"] == "blarglike"
    assert practice["notebook_sha256"] == (expected_notebook or release["notebook"])
    assert sha256((source / "agent.py").read_bytes()).hexdigest() == practice["source_sha256"]
    details = json.loads((folder / "gga_run_details.json").read_bytes())["per_game_results"]
    game, = details
    assert game["game_id"] == practice["game"] and game["elapsed_s"] == practice["game_s"]
    assert game["seed"] == practice["seed"]
    improvements = []
    previous = None
    accepted = different = pictured = count = 0
    last_frame = 0
    with (folder / "turns.jsonl").open() as turns:
        for line in turns:
            row = json.loads(line)
            count += 1
            frame = row["frame"]
            if frame <= last_frame or row["seconds"] != frame / 20:
                raise ValueError("Decision timeline is out of order")
            hud = pictures[row["image_sha256"]]
            pictured += hud is not None
            different += hud != row.get("hud")
            value = (hud["floor"], hud["nutrients"], hud["score"]) if hud is not None and hud == row.get("hud") else None
            if value and previous and previous[0] == value and frame - last_frame == 4:
                accepted += 1
                if not improvements or value[2] > improvements[-1]["score"]:
                    improvements.append({"score": value[2], "floor": value[0], "nutrients": value[1],
                                         "first_frame": last_frame, "confirmed_frame": frame,
                                         "picture_pair": [previous[1], row["image_sha256"]]})
            previous = (value, row["image_sha256"])
            last_frame = frame
    if count != practice["steps"]:
        raise ValueError("Missing decisions")
    if endpoints is None:
        endpoints = {"full": game["elapsed_s"]}
    points = {}
    for name, end in endpoints.items():
        if not 0 < end <= game["elapsed_s"]:
            raise ValueError(f"No Mac game coverage through {end} seconds")
        confirmed = [point for point in improvements if point["confirmed_frame"] / 20 <= end]
        points[name] = {"through_game_s": end, "highest_confirmed": confirmed[-1] if confirmed else None}
    return {"notebook": practice["notebook_sha256"], "game_s": game["elapsed_s"], "seed": game["seed"],
            "decisions": count, "unique_jpegs": len(pictures), "pictures_with_valid_hud": pictured,
            "different_from_live_reader": different, "confirmed_pairs": accepted, "best_at": points,
            "improvements": improvements, "organizer_raw_score": game["score"],
            "organizer_saved_score": practice["gateway_row"]["score"]}


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("source", type=Path)
    cli.add_argument("camera", type=Path)
    cli.add_argument("--linux", type=Path, help="Verified native clock results")
    args = cli.parse_args()
    endpoints = {"full": 600}
    if args.linux:
        for arch, host in json.loads(args.linux.read_bytes()).items():
            for profile, game in host["runs"].items():
                endpoints[f"{arch}-{profile}"] = game["game_s"]
    result = read_camera(args.source.resolve(), args.camera.resolve(), endpoints)
    print(json.dumps(result, indent=2, allow_nan=False))
