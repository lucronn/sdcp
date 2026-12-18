"""Export the visible Q rows and HUD balances from the recorded organizer images."""

import argparse
import gzip
import json
from hashlib import sha256
from io import BytesIO
from pathlib import Path

from PIL import Image

HERE = Path(__file__).resolve().parent


def crop_board(data):
    with Image.open(BytesIO(data)) as im:
        assert im.size == (1600, 900)
        im.draft("RGB", (480, 270))
        return im.convert("RGB").resize((960, 540), Image.Resampling.BILINEAR)


def export(games, assets, destination):
    destination.mkdir(parents=True, exist_ok=True)
    records = {}
    for name, game in games:
        last_order = None
        for step, turn in zip(game["policy"], game["turns"], strict=True):
            frame = turn["frame"]
            is_q = (turn["tool"], turn["params"]) == ("press_key", {"key": "q"})
            if is_q:
                last_order = frame
            if last_order is None or frame - last_order > 32:
                continue
            if not is_q and not (
                step["before"] and step["before"]["action"] == "build"
            ):
                last_order = None
                continue
            h = turn["image_sha256"]
            assert step["picture"] == h
            raw = (assets / (h + ".jpg")).read_bytes()
            assert sha256(raw).hexdigest() == h
            board = crop_board(raw)
            fields = board.crop((0, 498, 960, 526))
            fields.save(destination / (h + "-hud.png"))
            item = records.setdefault(h, {})
            item["hud"] = sha256(
                (destination / (h + "-hud.png")).read_bytes()
            ).hexdigest()
            if is_q:
                px, py = step["held"]["pointer"]
                x, y = round(px * 960 / 1600), round(py * 540 / 900)
                pt = step["before"]["hover"] or step["before"]["point"]
                assert [x, y] == pt
                tooltip = board.crop((x - 12, y + 16, x + 408, y + 100))
                tooltip.save(destination / (h + "-offer.png"))
                item["offer"] = sha256(
                    (destination / (h + "-offer.png")).read_bytes()
                ).hexdigest()
    return records


def games():
    for path in sorted((HERE / "games").glob("*.json.gz")):
        yield path.name, json.loads(gzip.decompress(path.read_bytes()))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("assets", type=Path)
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    print(
        json.dumps(
            export(games(), args.assets, args.destination), indent=2, sort_keys=True
        )
    )
