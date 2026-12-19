"""Reconcile two physical strafes and one jump with the public spectator pictures."""
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys
import tarfile

from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from check import picture, rails, read


def crate_stripe(image):
    pixels = image.load()
    for y in range(182, 239):
        yellow = 0
        for x in range(92, 239):
            r, g, b = pixels[x, y]
            if r > 225 and g > 197 and g - b > 48 and r - b > 72:
                yellow += 1
        if yellow >= 36:
            return y
    return None


def guest():
    with tarfile.open(HERE / "originals.tar.gz") as tape, tarfile.open(HERE.parent / "originals.tar.gz") as prior:
        controller = tape.extractfile("ladder_settled.py").read()
        assert controller == prior.extractfile("ladder_settled.py").read()
        entry = json.loads(read(tape, "entry.json"))
        assert entry["control"] == {"type": "button", "code": "left"} and entry["down"] < entry["up"]
        assert entry["before"]["surface"] == entry["after"]["surface"] == "9"
        assert entry["before"]["timestamp_ns"] < entry["input_start_ns"] < entry["input_end_ns"] < entry["after"]["timestamp_ns"]
        for state in (entry["before"], entry["after"]):
            im = Image.open(BytesIO(read(tape, state["file"]))).convert("RGBA")
            assert sha256(im.tobytes()).hexdigest() == state["sha256"]
        trial = json.loads(read(tape, "east-ladder.json"))
        rows = trial["rows"]
        assert trial["result"] == "returned"
        assert [r.get("key") for r in rows] == [None, None, "KeyD", "KeyA", None]
        assert entry["after"]["timestamp_ns"] < rows[0]["observed_ns"]
        result = []
        for index,row in enumerate(rows):
            if index:
                previous = rows[index - 1]
                assert previous["observed_ns"] < row["observed_ns"] and previous["frame"] < row["frame"]
                if "key" in row:
                    assert previous["observed_ns"] < row["input_start_ns"] < row["input_end_ns"] < row["observed_ns"]
                    assert row["down"] < row["up"]
            result.append(dict(seconds=round((row["observed_ns"] - rows[1]["observed_ns"]) / 1e9, 3),
                               key=row.get("key"), rung_center=row["x"], rails=rails(picture(tape,row["file"]))))
        start = result[1]["rails"]
        assert result[0]["rails"] == result[-1]["rails"] == start and result[-1]["rung_center"] == result[1]["rung_center"]
        assert all(start_x - away_x >= 8 for start_x, away_x in zip(start, result[2]["rails"]))
        jump = json.loads(read(tape, "jump-one.json"))
        pictures = jump["rows"]
        assert jump["result"] == "finished" and len(pictures) == 17
        assert rows[-1]["observed_ns"] < pictures[0]["ns"]
        assert all(a["ns"] < b["ns"] and a["frame"] < b["frame"] for a,b in zip(pictures,pictures[1:]))
        down, up = jump["down"], jump["up"]
        assert pictures[1]["ns"] < int(down["start_ns"]) <= jump["cue_ns"] < int(up["end_ns"]) < pictures[2]["ns"]
        assert down["emissions"] == up["emissions"] == 2 and jump["release"]["emissions"] == 0
        stripe = [crate_stripe(picture(tape,r["file"])) for r in pictures]
        assert None not in stripe and stripe[0] == stripe[1] == stripe[-1]
        peak = max(stripe)
        landing = next(i for i in range(stripe.index(peak)+1,len(stripe)) if stripe[i] == stripe[0])
        return dict(controller_sha256=sha256(controller).hexdigest(), strafe=result,
                    jump=dict(hold_ms=round((int(up["end_ns"])-jump["cue_ns"])/1e6,2),
                              observed_stripe_rows=stripe, peak_shift=peak-stripe[0],
                              first_return_s=round((pictures[landing]["ns"]-jump["cue_ns"])/1e9,3)))


def spectator():
    games = {}
    with tarfile.open(HERE / "spectator.tar.xz", "r|xz") as tape:
        for item in tape:
            if item.name == "frames.json":
                record = json.load(tape.extractfile(item))
            else:
                digest = Path(item.name).stem
                data = tape.extractfile(item).read()
                assert item.name == "game/" + digest + ".jpg" and sha256(data).hexdigest() == digest
                games[digest] = data
    assert record["crop_xywh"] == [0,80,1280,720]
    unique = {}
    rows = record["frames"]
    for i,row in enumerate(rows):
        if i:
            assert row["seq"] > rows[i-1]["seq"] and row["ns"] > rows[i-1]["ns"]
        digest = row["picture"]
        if digest not in unique:
            with Image.open(BytesIO(games[digest])) as game:
                assert game.size == (1280,720)
                patch = game.convert("RGB").crop((390,188,638,428))
            try:
                edges = rails(patch)
            except AssertionError:
                edges = None
            unique[digest] = edges, crate_stripe(patch)
        row["rails"], row["stripe"] = unique[digest]
    assert set(unique) == set(games)
    return rows, games


def check():
    result = guest()
    rows, _ = spectator()
    start, away = [result["strafe"][i]["rails"] for i in (1,2)]
    def first(test, after=-1):
        return next(i for i,r in enumerate(rows) if i > after and test(r))
    initial = first(lambda r: r["rails"] == start)
    outbound = first(lambda r: r["rails"] == away, initial)
    returned = first(lambda r: r["rails"] == start, outbound)
    baseline = result["jump"]["observed_stripe_rows"][0]
    peak = baseline + result["jump"]["peak_shift"]
    highest = first(lambda r: r["stripe"] == peak, returned)
    landed = first(lambda r: r["stripe"] == baseline, highest)
    assert all(r["rails"] == start for r in rows[returned:])
    result["public_viewer"] = dict(frames=len(rows), distinct_game_pictures=len({r["picture"] for r in rows}),
        duration_s=round((rows[-1]["ns"]-rows[0]["ns"])/1e9,3), start_rails=start, outbound_rails=away,
        returned_rails=rows[returned]["rails"], jump_stripe_rows=[baseline,peak,baseline],
        observed_indices=dict(initial=initial,outbound=outbound,returned=returned,jump_peak=highest,landed=landed))
    return result


if __name__ == "__main__":
    print(json.dumps(check(), indent=2))
