"""Check fixed one-second windows of game footage with the production desktop watch."""

import asyncio
import json
import sys
from argparse import ArgumentParser
from collections import Counter
from functools import lru_cache
from hashlib import sha256
from pathlib import Path

from PIL import Image
from score import HERE, PADS, pads, read_game

sys.path.insert(0, str(HERE.parents[1] / "desktop-demos/selected-pixel-return"))
from verify import exercise


async def check(root, recorded=None):
    cases = {}
    for case in ("fresh", "transfer"):
        path = root / (case + "-trial")
        camera = dict(read_game(path)[0])
        with Image.open(path / "pictures" / (camera[1] + ".jpg")) as first:
            centers = pads(first)

        @lru_cache(maxsize=256)
        def field(key, x, y, folder=path):
            with Image.open(folder / "pictures" / (key + ".jpg")) as im:
                return im.crop((x - 8, y - 8, x + 8, y + 8)).convert("RGBA")

        outcomes, rows = Counter(), []
        for start in range(1, max(camera) - 19, 20):
            for pad, (x, y) in zip(PADS, centers):
                frames = [
                    (t, t * 50_000_000, field(camera[t], x, y))
                    for t in range(start, start + 20)
                ]
                run = sha256(f"{case}/{start}/{pad}".encode()).hexdigest()[:32]
                existing = (
                    None
                    if recorded is None
                    else recorded[case]["windows"][len(rows)]["watch"]
                )
                item = await exercise(frames, run, existing)
                outcomes[item["status"]] += 1
                rows.append({"pad": pad, "origin": [x - 8, y - 8], "watch": item})
        field.cache_clear()
        cases[case] = {
            "windows": rows,
            "outcomes": dict(outcomes),
            "invisible_at_endpoints": sum(
                row["watch"]["status"] == "returned" and row["watch"]["endpoints_equal"]
                for row in rows
            ),
        }
    return cases


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("records", type=Path)
    cli.add_argument(
        "--sdcp",
        type=Path,
        help="Use the production guest and host with a playback transport",
    )
    cli.add_argument("--write", action="store_true")
    args = cli.parse_args()
    dest = HERE / "desktop-receipts.json"
    if args.sdcp:
        sys.path.insert(0, str(args.sdcp.resolve()))
    elif args.write:
        cli.error("Recording new receipts requires --sdcp.")
    result = asyncio.run(
        check(args.records, None if args.sdcp else json.loads(dest.read_bytes()))
    )
    if args.write:
        dest.write_text(json.dumps(result, indent=2) + "\n")
    else:
        assert result == json.loads(dest.read_bytes())
    for case, value in result.items():
        print(case, value["outcomes"], value["invisible_at_endpoints"])
