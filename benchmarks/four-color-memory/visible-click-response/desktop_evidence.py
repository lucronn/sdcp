"""Replay accepted click coordinates through the ordinary SDCP desktop change watch."""
import argparse
import asyncio
from contextlib import asynccontextmanager
from functools import lru_cache
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import sys
from types import SimpleNamespace
from unittest.mock import patch

from PIL import Image

HERE = Path(__file__).resolve().parent
Publications = run_path(str(HERE.parents[1] / "desktop-demos/selected-pixel-return/verify.py"))["Publications"]


@lru_cache(maxsize=768)
def field(path, x, y):
    assert sha256(path.read_bytes()).hexdigest() == path.stem
    with Image.open(path) as picture:
        return picture.crop((x-4, y-4, x+5, y+5)).convert("RGBA")


async def watch(frames, run):
    from desktop import selected_change
    from desktop.text_readback import parse_request
    from deploy.vps.text_readback import TextReader

    selection = [0,0,9,9]
    source = Publications(frames, selection, run)
    @asynccontextmanager
    async def exchange(wire):
        request = parse_request(json.dumps(wire).encode())
        clock = SimpleNamespace(monotonic_ns=lambda: source.clock)
        with patch.object(selected_change, "time", clock):
            yield await selected_change.watch(request, frames=source, crops=source, seconds=.05)

    client = TextReader(lambda: None)
    client.exchange = exchange
    with patch.object(selected_change, "encode_png", side_effect=AssertionError("Unexpected image payload")):
        return await client.read_change(dict(run_id=run, width=9, height=9, scale=1,
                                             bounds=selection, change_grid=[1,1]))


async def check(root, scores):
    results = []
    other_pads = []
    for case, pair in scores.items():
        for role, row in pair.items():
            folder = root / (case + "-" + role)
            packets = json.loads((folder/"pictures.json").read_bytes())
            pics = {round(t*20):k for packet in packets for t,k in packet["recent"]}
            for turn in row["audit"]["rounds"]:
                if not turn["completed"]:
                    continue
                for click, expected in zip(turn["answers"], turn["echo_frames"], strict=True):
                    start = click["requested"]
                    x,y = click["point"]["x"],click["point"]["y"]
                    run = sha256(f"{case}/{role}/{start}".encode()).hexdigest()[:32]
                    frames = [(t,t*50_000_000,field(folder/"pictures"/(pics[t]+".jpg"), x, y))
                              for t in range(start,min(start+11,max(pics))+1)]
                    reply = await watch(frames, run)
                    found = frames[int(reply["frame_id"])-1][0] if reply["status"]=="changed_cells" else None
                    if found is not None:
                        assert reply["cells"]==["1"] and int(reply["timestamp_ns"])==found*50_000_000
                    assert "png_base64" not in reply
                    results.append(dict(case=case,role=role,requested=start,applied=click["applied"],
                                        point=[x,y],camera_echo=expected,desktop_change=found,receipt=reply))
                    if click == turn["answers"][0]:
                        # During the first click of each round, watch a second pad over the same frames.
                        boxes = row["audit"]["round_pads"][str(turn["level"])]
                        others = [((l+r)//2,(t+b)//2) for name,(l,t,r,b) in boxes.items() if name != click["target"]]
                        ox,oy = max(others,key=lambda p:(p[0]-x)**2+(p[1]-y)**2)
                        witness = [(t,t*50_000_000,field(folder/"pictures"/(pics[t]+".jpg"),ox,oy))
                                   for t in range(start,expected+1)]
                        other = await watch(witness, sha256((run+"/other").encode()).hexdigest()[:32])
                        assert "png_base64" not in other
                        other_pads.append(dict(case=case,role=role,level=turn["level"],point=[ox,oy],receipt=other))
    return dict(inputs=len(results), same_frame=sum(r["desktop_change"]==r["camera_echo"] for r in results),
                other_count=len(other_pads), other_quiet=sum(r["receipt"]["status"]=="equal_samples" for r in other_pads),
                image_bytes=0, clicks=results, other_pads=other_pads)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("sdcp","records","scores","output"):
        parser.add_argument(name,type=Path)
    parser.add_argument("--cases",nargs="+",help="Restrict the replay to these scored cases")
    args = parser.parse_args()
    sys.path.insert(0, str(args.sdcp.resolve()))
    scores = json.loads(args.scores.read_bytes())
    if args.cases:
        scores = {name:scores[name] for name in args.cases}
    results = asyncio.run(check(args.records,scores))
    args.output.write_text(json.dumps(results,separators=(",",":"))+"\n")
    print(results["same_frame"], "of", results["inputs"], "on the independent camera's first response frame")
