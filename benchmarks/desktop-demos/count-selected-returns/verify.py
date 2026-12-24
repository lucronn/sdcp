"""Replay original selected pixels through the guest and host, or audit saved receipts."""
import asyncio
from argparse import ArgumentParser
from collections import Counter
from contextlib import asynccontextmanager
from hashlib import sha256
import json
from pathlib import Path
import sys
from types import SimpleNamespace
from unittest.mock import patch

from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "selected-pixel-return"))
from importlib.util import module_from_spec, spec_from_file_location
loader = spec_from_file_location("first_return_verifier", HERE.parent / "selected-pixel-return/verify.py")
previous = module_from_spec(loader)
loader.loader.exec_module(previous)
sys.path.insert(0, str(HERE.parents[1] / "four-color-memory/one-new-light"))
from score import PADS, pads, read, read_game


def samples(records):
    for case, frames in previous.editor_fields():
        yield "Editor / " + case["word"], case["field"], frames
    for name, path in (("Frogger", ""), ("Breakout", "paddle"), ("Four in a row", "columns")):
        frames = list(previous.camera_images(previous.SITE / "camera-replay" / path))
        w, h = frames[0][2].size
        for row in range(6):
            for col in range(8):
                box = (col*w//8, row*h//6, (col+1)*w//8, (row+1)*h//6)
                yield name, box, [(i, ns, im.crop(box).convert("RGBA")) for i, ns, im in frames]
    for case in ("only-new", "show-all"):
        root = records / (case + "-trial")
        goal = "Repeat the growing pattern of flashing pads in order."
        pictures = dict(read_game(root, goal)[0])
        with Image.open(root / "pictures" / (pictures[1] + ".jpg")) as first:
            centers = pads(first)
        for (x, y), pad in zip(centers, PADS):
            box = (x-8, y-8, x+8, y+8)
            fields = {}
            for key in set(pictures.values()):
                path = root / "pictures" / (key + ".jpg")
                assert sha256(path.read_bytes()).hexdigest() == key
                with Image.open(path) as im:
                    fields[key] = im.crop(box).convert("RGBA")
            for first in range(1, max(pictures)-38, 40):
                yield case + " / " + pad, box, [
                    (i, i*50_000_000, fields[pictures[i]]) for i in range(first,first+40)
                ]


async def replay(frames, run, selection):
    from deploy.vps.text_readback import TextReader
    from desktop import selected_change
    from desktop.text_readback import parse_request

    feed = previous.Publications(frames, selection, run)
    @asynccontextmanager
    async def exchange(request):
        req = parse_request(json.dumps(request).encode())
        with patch.object(selected_change, "time", SimpleNamespace(monotonic_ns=lambda: feed.clock)):
            yield await selected_change.watch(req, frames=feed, crops=feed, seconds=.025)
    reader = TextReader(lambda: None)
    reader.exchange = exchange
    with patch.object(selected_change, "encode_png", side_effect=AssertionError("Encoded an image")), \
            patch("deploy.vps.text_readback.recognize", side_effect=AssertionError("Ran OCR")):
        return await reader.read_change(dict(run_id=run, width=selection[2], height=selection[3],
                                            scale=1, bounds=selection, watch_cycles=True))


async def check(records, saved):
    rows = []
    for name, bounds, frames in samples(records):
        selection = [0,0,*frames[0][2].size]
        run = sha256(f"{name}/{bounds}/{frames[0][0]}".encode()).hexdigest()[:32]
        receipt = await replay(frames, run, selection) if saved is None else saved["rows"][len(rows)]["receipt"]
        # Ground truth compares every byte, independently of the guest revision/patch code.
        original = frames[0][2].tobytes()
        equality = [im.tobytes() == original for _,_,im in frames]
        edges = [i for i in range(1,len(frames)) if equality[i] != equality[i-1]]
        assert receipt == dict(status="cycles",run_id=run,selection=selection,surface_id="1",
                               baseline_frame="1",frame_id=str(len(frames)),timestamp_ns=str(frames[-1][1]),
                               edges=[str(i+1) for i in edges]), (name,bounds,receipt)
        rows.append(dict(source=name,area=list(bounds),first=frames[0][0],last=frames[-1][0],
                         edges=[frames[i][0] for i in edges],returns=len(edges)//2,
                         endpoints_equal=equality[-1],image_bytes=0,
                         receipt_bytes=len(json.dumps(receipt,separators=(",",":")).encode()),receipt=receipt))
    return dict(selections=len(rows),count_histogram=dict(sorted(Counter(str(r["returns"]) for r in rows).items())),
                multiple=sum(r["returns"]>=2 for r in rows),
                multiple_with_equal_endpoints=sum(r["returns"]>=2 and r["endpoints_equal"] for r in rows),
                rows=rows)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("records", type=Path)
    cli.add_argument("--sdcp", type=Path)
    cli.add_argument("--write", action="store_true")
    args = cli.parse_args()
    target = HERE / "results.json"
    if args.sdcp:
        sys.path.insert(0,str(args.sdcp.resolve()))
    elif args.write:
        cli.error("--write requires --sdcp")
    report = asyncio.run(check(args.records, None if args.sdcp else read(target)))
    if args.write:
        target.write_text(json.dumps(report, indent=2) + "\n")
    else:
        assert read(target) == report
    print({k:v for k,v in report.items() if k != "rows"})
