"""Check the published crops and balances against the full organizer pictures."""

import argparse
import json
import tarfile
from hashlib import sha256
from io import BytesIO
from pathlib import Path

from PIL import Image

from pictures import HERE, crop_board, games


def verify(archive):
    labels = json.loads((HERE / "labels.json").read_bytes())
    origins = {row["source"]: row for row in labels}
    points = {row["source"]: row["point"] for row in labels}
    proof = json.loads((HERE / "proof.json").read_bytes())
    files = {key + ".jpg" for key in (*origins, *proof)}
    for _, game in games():
        for turn, step in zip(game["turns"], game["policy"], strict=True):
            if turn["tool"] == "press_key" and turn["params"] == {"key": "q"}:
                point = step["before"]["hover"] or step["before"]["point"]
                key = turn["image_sha256"]
                assert points.setdefault(key, point) == point
            dig = turn.get("dig_outcome", {})
            if dig.get("outcome") == "excavated":
                files.add(game["images"][dig["image"]])
    seen = set()
    manifest = json.loads((HERE / "asset.json").read_bytes())
    assert (
        archive.stat().st_size == manifest["bytes"]
        and sha256(archive.read_bytes()).hexdigest() == manifest["sha256"]
    )

    def compare(part, file):
        with Image.open(file) as expected:
            assert (part.size, part.tobytes()) == (
                expected.size,
                expected.convert("RGB").tobytes(),
            )

    with tarfile.open(archive, "r|gz") as src:
        for member in src:
            assert member.isfile() and member.name in files and member.name not in seen
            data = src.extractfile(member).read()
            h = sha256(data).hexdigest()
            assert member.name == h + Path(member.name).suffix
            seen.add(member.name)
            if member.name.endswith(".png"):
                with Image.open(BytesIO(data)) as im:
                    im.verify()
                continue
            board = crop_board(data)
            if h in points:
                x, y = points[h]
                text = board.crop((x - 12, y + 16, x + 408, y + 100))
                if h in origins:
                    compare(text, HERE / "crops" / (h + ".png"))
                if "offer" in proof.get(h, {}):
                    compare(text, HERE / "proof" / (h + "-offer.png"))
            if h in proof:
                compare(
                    board.crop((0, 498, 960, 526)), HERE / "proof" / (h + "-hud.png")
                )
    assert seen == files
    return {
        "originals": len(seen),
        "labeled_tooltips": len(origins),
        "purchase_frames": len(proof),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    print(json.dumps(verify(parser.parse_args().archive)))
