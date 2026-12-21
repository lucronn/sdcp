"""Save lossless source crops for each new excavation and recheck them without a download."""

import argparse
import gzip
import json
from hashlib import sha256
from io import BytesIO
from pathlib import Path

from PIL import Image

from survey import CAVE_BLOCK_PROBES, applied, cave_ink, cave_rock, cave_vote, readers


def read(path):
    return json.loads(path.read_bytes())


def pack(run, study):
    destination = study / "proof"
    destination.mkdir(exist_ok=True)
    for dig in read(study / "history.json")["newly_confirmed"]:
        x, y = dig["point"]
        for sample in dig["pictures"]:
            key = sample["image"]
            data = (run / "pictures" / (key + ".jpg")).read_bytes()
            assert sha256(data).hexdigest() == key
            with Image.open(BytesIO(data)) as image:
                image.draft("RGB", (480, 270))
                board = image.convert("RGB").resize(
                    (960, 540), Image.Resampling.BILINEAR
                )
            strip = Image.new("RGB", (96, 28))
            strip.paste(board.crop((x - 6, y - 6, x + 7, y + 7)), (0, 0))
            strip.paste(board.crop((749, 498, 829, 526)), (16, 0))
            strip.save(destination / f"{sample['frame']}-{x}-{y}.png")


def check(study):
    history = read(study / "history.json")
    survey = read(study / "survey.json")
    packets = json.loads(gzip.decompress((study / "pictures.json.gz").read_bytes()))
    rows = {
        r["frame"]: r
        for r in map(
            json.loads,
            gzip.decompress((study / "turns.jsonl.gz").read_bytes()).splitlines(),
        )
    }
    pictures = {}
    held = {}
    for p in packets:
        assert rows[p["frame"]]["image_sha256"] == p["image"]
        held[p["frame"]] = p["held"].get("pointer")
        for ts, key in p["recent"]:
            tick = round(ts * 20)
            assert abs(ts * 20 - tick) < 1e-5 and pictures.setdefault(tick, key) == key
    assert list(rows) == list(range(4, 2400, 4)) and all(
        applied(rows[f - 4], rows[f]) for f in range(8, 2400, 4)
    )
    assert history["decisions"] == survey["replies"] == len(rows) and survey["clean"]
    assert (
        read(study / "practice.json")["notebook_sha256"]
        == survey["notebook"]
        == read(study.parent / "identity.json")["notebook"]
    )
    independent = readers()[1]
    new = {v["pictures"][0]["frame"] for v in history["newly_confirmed"]}
    assert set(history["original"]).isdisjoint(new)
    assert set(history["original"]) | new == set(history["updated"])
    assert history["new_summary"]["excavated"] == len(history["updated"])
    assert history["old_summary"]["excavated"] == len(history["original"])
    for dig in history["newly_confirmed"]:
        x, y = dig["point"]
        click, previous, current = dig["pictures"]
        start = click["frame"]
        assert rows[start]["params"] == {"x": round(x * 5 / 3), "y": round(y * 5 / 3)}
        assert rows[start]["tool"] == "click"
        assert (
            rows[start + 4]["previous"]["run_frame"]
            == dig["applied"]
            < previous["frame"]
            == current["frame"] - 1
        )
        assert all(
            rows[f]["tool"] == "skip" for f in range(start + 4, current["frame"], 4)
        )
        assert all(
            held[f] == [round(x * 5 / 3), round(y * 5 / 3)]
            and rows[f].get("cave_scene") == "battle"
            for f in range(start + 4, current["frame"] + 1, 4)
        )
        for idx, reading in enumerate(dig["pictures"]):
            frame = reading["frame"]
            assert pictures[frame] == reading["image"]
            with Image.open(study / "proof" / f"{frame}-{x}-{y}.png") as strip:
                assert strip.size == (96, 28)
                colors = [
                    strip.getpixel((6 + dx, 6 + dy)) for dx, dy in CAVE_BLOCK_PROBES
                ]
                votes = [cave_rock(color) for color in colors]
                assert (
                    votes == reading["votes"] and cave_vote(*colors) == reading["kind"]
                )
                assert (
                    independent(cave_ink(strip.crop((16, 0, 96, 28))), 0)
                    == reading["stone"]
                )
                if idx:
                    assert (
                        reading["kind"] != click["kind"]
                        and votes.count(click["kind"]) < 3
                        and reading["stone"] > click["stone"]
                    )
                else:
                    assert click["kind"] is not None and votes.count(click["kind"]) >= 3
    return {
        "decisions": len(rows),
        "original": len(history["original"]),
        "updated": len(history["updated"]),
        "new": len(new),
    }


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("study", type=Path)
    cli.add_argument("--pack", type=Path, metavar="RUN")
    args = cli.parse_args()
    if args.pack:
        pack(args.pack, args.study)
    print(json.dumps(check(args.study)))
