"""Compare both first attempts and verify the photographed forward step on April."""
from argparse import ArgumentParser
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from statistics import median

from PIL import Image


def keys(turn):
    return [key for step in turn["params"].get("steps", []) for key in step["keys"]]


def read_game(root):
    turns = [json.loads(line) for line in (root / "turns.jsonl").read_bytes().splitlines()]
    packets = json.loads((root / "pictures.json").read_bytes())
    frames = {round(sec * 20): digest for packet in packets for sec, digest in packet["recent"]}
    for turn, packet in zip(turns, packets, strict=True):
        assert turn["frame"] == packet["frame"] and frames[turn["frame"]] == turn["image_sha256"]
    walks = [turn["seconds"] for turn in turns if keys(turn) == ["w"]]
    gaps = [b - a for a, b in zip([0] + walks, walks + [60])]
    return turns, packets, frames, {"forward_commands": len(walks), "last_forward_seconds": walks[-1],
                                    "longest_without_forward_seconds": round(max(gaps), 2)}


def wall(root, frame, digest):
    jpg = (root / "pictures" / (digest + ".jpg")).read_bytes()
    assert sha256(jpg).hexdigest() == digest
    with Image.open(BytesIO(jpg)) as image:
        assert image.size == (1000, 760)
        rgb = image.convert("RGB").load()
        floor = rgb[500, 679]
        assert min(floor) > 200 and max(floor) - min(floor) < 10
        heights = []
        for x in (496, 498, 500, 502, 504):
            edge = next(y for y in range(381, 680) if max(abs(a-b) for a,b in zip(rgb[x,y],floor)) <= 17)
            heights.append(edge - 380)
        return {"frame": frame, "seconds": frame/20, "jpeg": digest,
                "wall_pixels_below_horizon": median(heights), "center_rgb": rgb[500,380]}


def compare(root, layout):
    old = read_game(root / ("branch-" + layout))
    revised = root / ("sweep-" + layout)
    new = read_game(revised)
    assert set(old[2]) == set(new[2]) and len(old[2]) == 1196
    assert old[2][1] == new[2][1]
    matches = [(a["tool"], a["params"]) == (b["tool"], b["params"])
               for a, b in zip(old[0], new[0], strict=True)]
    result = {"earlier": old[3], "revised": new[3], "shared_moves": len(matches),
              "identical_moves": sum(matches), "shared_pictures": len(old[2]),
              "identical_pictures": sum(digest == new[2][frame] for frame, digest in old[2].items())}
    if all(matches):
        return result
    index = matches.index(False)
    first = new[0][index]
    assert keys(old[0][index]) == ["ArrowRight"] and keys(first) == ["w"]
    result["first_changed_seconds"] = first["seconds"]
    result["identical_pictures_through_first_change"] = sum(
        old[2][f] == new[2][f] for f in range(1, first["frame"] + 1))
    # The organizer reports when each command arrived in the following receipt.
    samples = []
    for turn, following, packet in zip(new[0][index:], new[0][index+1:], new[1][index+1:]):
        if keys(turn) != ["w"]:
            break
        ack = following["previous"]
        assert ack["ok"] and ack["tool"] == "sequence" and packet["held"]["keys"] == ["w"]
        for tick in range(ack["run_frame"], packet["frame"] + 1):
            samples.append(wall(revised, tick, new[2][tick]))
    assert len(samples) >= 4 and len({tuple(s["center_rgb"]) for s in samples}) == 1
    heights = [s["wall_pixels_below_horizon"] for s in samples]
    assert heights == sorted(heights) and len(set(heights)) >= 4
    result["forward_effect"] = samples
    return result


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("originals", type=Path)
    args = cli.parse_args()
    print(json.dumps({layout: compare(args.originals, layout) for layout in ("c","d")}, indent=2))
