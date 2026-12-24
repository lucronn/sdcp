"""Replay the production selected-area watch and host verifier on public camera pixels."""
import argparse
import asyncio
from collections import Counter
from contextlib import asynccontextmanager
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import struct
import sys
from types import SimpleNamespace
from unittest.mock import patch
import zlib

from PIL import Image

HERE = Path(__file__).resolve().parent
SITE = HERE.parents[2] / "site"


def digest(data):
    return sha256(data).hexdigest()


def camera_images(directory):
    """Reconstruct full standalone JPEGs and check the original camera's RGB hash."""
    camera = json.loads((directory / "camera.json").read_bytes())
    header, blocks, image = None, [], None
    for item in camera["frames"]:
        if not item["repeat_previous"]:
            wire = (directory / "updates" / f'{item["frame"]}.bin').read_bytes()
            assert digest(wire) == item["wire_sha256"]
            raw = zlib.decompress(wire)
            h, n, changed = struct.unpack_from("<III", raw)
            pos = 12
            if h:
                header, blocks = raw[pos:pos+h], [None] * n
                pos += h
            for _ in range(changed):
                index, length = struct.unpack_from("<HI", raw, pos)
                pos += 6
                blocks[index] = raw[pos:pos+length]
                pos += length
            assert pos == len(raw) and len(blocks) == n
            stream = [header]
            for i, block in enumerate(blocks):
                stream.extend((block, bytes((255, 217 if i+1 == n else 208+i%8))))
            jpeg = b"".join(stream)
            assert digest(jpeg) == item["canonical"]
            with Image.open(BytesIO(jpeg)) as picture:
                image = picture.convert("RGB")
        assert image is not None and digest(image.tobytes()) == item["rgb"]
        yield item["frame"], round(item["frame"] * 1e9 / camera["hz"]), image


def editor_fields():
    root = SITE / "word-history"
    for case in json.loads((root / "readings.json").read_bytes())["cases"]:
        x,y,w,h = case["field"]
        frames, fronts = [], []
        for item in case["sequence"]:
            data = (root / "frames" / (item["image"]+".png")).read_bytes()
            assert digest(data) == item["image"]
            with Image.open(BytesIO(data)) as im:
                field = im.crop((x,y,x+w,y+h)).convert("RGBA")
            assert digest(field.tobytes()) == item["field_sha256"]
            frames.append((item["frame"], item["sample_ns"], field))
            fronts.append(item["front"])
        assert fronts == list(range(fronts[0], fronts[-1]+1))
        yield case, frames


class Publications:
    """Supply consecutive local playback publications with the original field and sample clock."""
    def __init__(self, frames, selection, run):
        self.frames, self.selection, self.run = frames, selection, run
        self.index, self.clock, self.reads = -1, 0, 0

    async def next(self):
        self.index += 1
        if self.index == len(self.frames):
            await asyncio.Future()  # The production watch's outer deadline terminates this run.
        self.clock = self.frames[self.index][1]
        w,h = self.selection[2:]
        return dict(run_id=self.run,display=dict(width=w,height=h,scale=1),complete=True,
                    frame_id=str(self.index+1),timestamp_ns=str(self.clock),dropped_frames="0",damage=[],
                    cursor=dict(x=0,y=0,shape_hash=None),
                    regions=[dict(id="1",z_index=0,bounds=self.selection,damage=[],crop_token="replay",
                                  content_generation=str(self.index+1))])

    async def read_revision(self, token, run, bounds, *, previous):
        assert token == "replay" and run.hex() == self.run and list(bounds) == self.selection
        pixels = self.frames[self.index][2].tobytes()
        self.reads += 1
        return SimpleNamespace(run_id=run, surface_id=1,logical_bounds=bounds,physical_bounds=bounds,scale=1,
                               content_generation=self.index+1,frame_id=self.index+1,timestamp_ns=self.clock,
                               source_frame_id=self.index+1,kind="same" if previous and pixels==previous.rgba else "full",
                               rgba=pixels)

    async def close(self):
        pass


async def exercise(frames, run, recorded=None):
    if recorded is not None:
        return audit(frames, run, recorded["receipt"], recorded["scoped_reads"])
    from desktop import selected_change
    from desktop.text_readback import parse_request
    from deploy.vps.text_readback import TextReader

    w,h = frames[0][2].size
    selection = [0,0,w,h]
    assert frames[-1][1] - frames[0][1] <= 2_000_000_000
    assert all(a[0]<b[0] and a[1]<b[1] for a,b in zip(frames,frames[1:]))
    feed = Publications(frames, selection, run)
    @asynccontextmanager
    async def playback(request):
        req = parse_request(json.dumps(request).encode())
        clock = SimpleNamespace(monotonic_ns=lambda:feed.clock)
        with patch.object(selected_change,"time",clock):
            yield await selected_change.watch(req,frames=feed,crops=feed,seconds=.025)

    reader = TextReader(lambda: None)
    reader.exchange = playback
    with patch.object(selected_change,"encode_png",side_effect=AssertionError("encoded return image")), \
         patch("deploy.vps.text_readback.recognize",side_effect=AssertionError("ran OCR")):
        receipt = await reader.read_change(dict(run_id=run,width=w,height=h,scale=1,bounds=selection,watch_return=True))
    return audit(frames, run, receipt, feed.reads)


def audit(frames, run, receipt, reads):
    # Independent of the production comparator, transport and project dependencies.
    w,h = frames[0][2].size
    assert receipt["run_id"] == run and receipt["selection"] == [0,0,w,h] and receipt["surface_id"] == "1"
    hashes = [digest(image.tobytes()) for _,_,image in frames]
    left = next((i for i,v in enumerate(hashes) if v!=hashes[0]), None)
    back = None if left is None else next((i for i in range(left+1,len(hashes)) if hashes[i]==hashes[0]),None)
    status = "returned" if back is not None else "away" if left is not None else "equal_samples"
    end = back if back is not None else len(frames)-1
    assert receipt["status"] == status and int(receipt["baseline_frame"])==1 and int(receipt["frame_id"])==end+1
    assert int(receipt["timestamp_ns"])==frames[end][1] and "png_base64" not in receipt
    if left is not None:
        assert int(receipt["changed_frame"])==left+1 and int(receipt["changed_ns"])==frames[left][1]
    fields = {"status","run_id","selection","surface_id","baseline_frame","frame_id","timestamp_ns"}
    assert set(receipt) == (fields if left is None else fields | {"changed_frame","changed_ns"})
    assert end+1 == reads
    return dict(first=frames[0][0], last=frames[-1][0], pictures=len(frames), status=status,
                changed=frames[left][0] if left is not None else None,
                returned=frames[back][0] if back is not None else None,
                away_ms=round((frames[back][1]-frames[left][1])/1e6,3) if back is not None else None,
                endpoints_equal=hashes[0]==hashes[-1], scoped_reads=reads,
                receipt_bytes=len(json.dumps(receipt,separators=(",",":")).encode()),image_bytes=0,receipt=receipt)


async def measure(recorded=None):
    editors = []
    for i,(case,frames) in enumerate(editor_fields()):
        row = await exercise(frames,case["run"],recorded["editors"][i] if recorded else None)
        editors.append(dict(editor=case["app"],field=case["word"],**row))
    games = {}
    for name,folder in (("Frogger",""),("Breakout","paddle"),("Four in a row","columns")):
        frames = list(camera_images(SITE/"camera-replay"/folder))
        w,h = frames[0][2].size
        rows = []
        for y in range(6):
            for x in range(8):
                box = (x*w//8,y*h//6,(x+1)*w//8,(y+1)*h//6)
                crops = [(n,t,im.crop(box).convert("RGBA")) for n,t,im in frames]
                saved = recorded["games"][name]["regions"][len(rows)] if recorded else None
                row = await exercise(crops,"ab"*16,saved)
                rows.append(dict(column=x+1,row=y+1,box=box,**row))
        games[name] = dict(counts=dict(Counter(r["status"] for r in rows)), regions=rows)
    return dict(editors=editors,games=games)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("sdcp_checkout", type=Path,nargs="?",help="Development checkout to exercise the current guest and host")
    cli.add_argument("--write",action="store_true")
    args = cli.parse_args()
    if args.write and args.sdcp_checkout is None:
        cli.error("Writing new receipts requires the development checkout")
    recorded = None
    if args.sdcp_checkout:
        sys.path.insert(0,str(args.sdcp_checkout.resolve()))
    else:
        recorded = json.loads((HERE/"results.json").read_bytes())
    result = json.dumps(asyncio.run(measure(recorded)),indent=2)+"\n"
    if args.write:
        (HERE/"results.json").write_text(result)
    else:
        assert (HERE/"results.json").read_text()==result
    outcomes = json.loads(result)
    print(dict(Counter(e["status"] for e in outcomes["editors"])))
    for name,game in outcomes["games"].items():
        print(name,game["counts"])
