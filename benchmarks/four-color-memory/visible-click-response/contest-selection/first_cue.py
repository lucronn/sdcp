"""Replay two pre-click camera prefixes, changing only the earlier game's one different picture."""
from argparse import ArgumentParser
from hashlib import sha256
from itertools import islice
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2] / "unfamiliar-paddle"))
from camera_replay import camera_turns, participant


def first_cue(games, output, source, kit, books):
    from kaggle_evaluation.gga_gateway import _parse_action
    from PIL import Image, ImageChops
    output.mkdir(parents=True, exist_ok=False)
    names = ("memory", "trial")
    folders = {name: games / ("easy-" + name) for name in names}
    photos = {}
    for name, folder in folders.items():
        table = json.loads((folder / "pictures.json").read_bytes())
        photos[name] = {round(t*20): k for row in table[:5] for t, k in row["recent"]}
    different = [frame for frame, key in photos["trial"].items() if key != photos["memory"][frame]]
    if different != [10]:
        raise ValueError(f"The recorded prefixes do not have the expected one-picture difference: {different}")
    paths = {name: folder / "pictures" / (photos[name][10] + ".jpg") for name, folder in folders.items()}
    jpg = {key: file.read_bytes() for key, file in paths.items()}
    if any(sha256(raw).hexdigest() != photos[key][10] for key, raw in jpg.items()):
        raise ValueError("Different source camera bytes")
    with Image.open(paths["memory"]) as a, Image.open(paths["trial"]) as b:
        bounds = ImageChops.difference(a.convert("RGB"), b.convert("RGB")).getbbox()
    results = []
    for player, book in books.items():
        for camera in names:
            for swap in (False, True):
                label = f"{player}-{camera}-{'exchanged' if swap else 'original'}"
                moves = []
                opposite = names[1] if camera == names[0] else names[0]
                with participant(source, kit, book, output / label) as (client, _):
                    for turn, _, obs, tools, request in islice(camera_turns(folders[camera], 149, client.serialize_request), 5):
                        if swap and turn["frame"] == 12:
                            strip = [(t, jpg[opposite] if round(t*20) == 10 else raw) for t, raw in obs["frames"]]
                            assert all(round(t*20) != 10 for t, _ in obs["history"])
                            request = client.serialize_request("predict", {"observation": dict(obs, frames=strip), "tools": tools})
                        reply = client.send("predict", request)
                        if (reply.get("meta") or {}).get("error"):
                            raise RuntimeError(f"Notebook failed at {label} frame {turn['frame']}")
                        moves.append({"frame": turn["frame"], "action": list(_parse_action(reply))})
                results.append({"player": player, "camera": camera, "one_picture_exchanged": swap, "moves": moves})
    report = {"changed_frame": 10, "game_seconds": .5, "pixel_difference_bounds": bounds,
              "files": {name: photos[name][10] for name in names}, "cases": results}
    (output / "result.json").write_text(json.dumps(report, indent=2) + "\n")
    return report


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("games", "output", "source", "kit", "experimental", "integrated"):
        cli.add_argument(name, type=lambda arg: Path(arg).resolve())
    a = cli.parse_args()
    sys.path[:0] = [str(a.kit), str(a.source)]
    r = first_cue(a.games, a.output, a.source, a.kit, {"experimental": a.experimental, "integrated": a.integrated})
    print([(s["player"], s["camera"], s["one_picture_exchanged"], s["moves"][-1]["action"]) for s in r["cases"]])
