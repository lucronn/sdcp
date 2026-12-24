"""Compare the selected and candidate players on the same three archived court cameras."""
import argparse
from collections import Counter
from contextlib import ExitStack
from hashlib import sha256
from io import BytesIO
import json
import lzma
from pathlib import Path
from statistics import median
import shutil
import subprocess
import sys
from tempfile import TemporaryFile
from time import thread_time_ns
from unittest.mock import patch
import tarfile

from PIL import Image, ImageChops, ImageFilter

HERE = Path(__file__).resolve().parent
CASES = ("trial-a", "trial-b", "trial-mouse")
LANES = ("parent", "trial")


def digest(data):
    return sha256(data).hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def source_path(source, kit):
    sys.path[:0] = [str(source.resolve()), str(kit.resolve())]


def packets(recording):
    from gga.protocol import Observation, tools

    with ExitStack() as files:
        if recording.suffix == ".xz":
            # JPEG lookups revisit tar members. Decompress once, outside the participant clock.
            raw = files.enter_context(TemporaryFile())
            with lzma.open(recording, "rb") as packed:
                shutil.copyfileobj(packed, raw)
            raw.seek(0)
            archive = files.enter_context(tarfile.open(fileobj=raw))
        else:
            archive = files.enter_context(tarfile.open(recording))
        def member(name):
            return archive.extractfile(name).read()

        views = json.loads(member("pictures.json"))
        rows = [json.loads(line) for line in member("turns.jsonl").splitlines()]
        pictures = {}
        for row in views:
            for _, key in row["recent"]:
                if key not in pictures:
                    pictures[key] = member("pictures/" + key + ".jpg")
                    assert digest(pictures[key]) == key
    info = views[0]["info"]
    result = []
    for i, (p, r) in enumerate(zip(views, rows, strict=True), 1):
        assert r["frame"] == p["frame"] == i*4 and p["image"] == r["image_sha256"]
        assert p["recent"][-1][1] == p["image"]
        frames = [(t, pictures[k]) for t,k in p["recent"]]
        obs = Observation(image=frames[-1][1], elapsed_s=p["seconds"], frames=frames,
                          info=dict(info, remaining_s=round(30-p["seconds"], 5)),
                          held=p["held"], last_action=r["previous"], frame=p["frame"])
        result.append(obs)
    assert len(result) == 149
    return result, tools(info["width"], info["height"])


def play(sequence, catalog):
    from agent import Agent

    player = Agent()
    controls, costs = [], []
    for obs in sequence:
        start = thread_time_ns()
        reply = player.step(obs, catalog)
        costs.append(thread_time_ns() - start)
        controls.append([reply.tool, reply.params])
    return controls, costs


def timings(archives):
    result = {}
    for case in CASES:
        controls, ns = play(*packets(archives / (case + ".tar.xz")))
        result[case] = dict(controls=controls, ns=ns)
    return result


def reference(image):
    high = image.filter(ImageFilter.MaxFilter(3))
    low = image.filter(ImageFilter.MinFilter(3))
    return ImageChops.subtract(high, low).point([255 if i >= 35 else 0 for i in range(256)]).tobytes()


def evidence(archives):
    import paddle
    from change_scan import ContrastOutline

    results = {}
    for case in CASES:
        records = []
        full_outline = paddle.court_outline
        real_read = ContrastOutline.read
        def inspect(reader, gray, threshold):
            image = real_read(reader, gray, threshold)
            assert image is not None and threshold == 35
            data = image.tobytes()
            assert data == full_outline(gray).tobytes() == reference(gray)
            records.append(dict(pixels=gray.width*gray.height, updated=reader.updated, sha256=digest(data)))
            return image
        with patch.object(ContrastOutline, "read", inspect):
            controls, _ = play(*packets(archives / (case + ".tar.xz")))
        assert records
        results[case] = dict(masks=len(records), pixels=sum(r["pixels"] for r in records),
                             updated=sum(r["updated"] for r in records), records=records,
                             controls=controls)
    return results


def editors():
    from change_scan import ContrastOutline, contrast_reader

    home = HERE.parents[2] / "site/word-history"
    rows = []
    for case in read(home / "readings.json")["cases"]:
        reader = ContrastOutline(contrast_reader())
        count = updates = pixels = 0
        x, y, w, h = case["field"]
        for item in case["sequence"]:
            data = (home / "frames" / (item["image"] + ".png")).read_bytes()
            assert digest(data) == item["image"]
            with Image.open(BytesIO(data)) as image:
                rgba = image.crop((x,y,x+w,y+h)).convert("RGBA")
            assert digest(rgba.tobytes()) == item["field_sha256"]
            gray = rgba.convert("L")
            mask = reader.read(gray, 35)
            assert mask.tobytes() == reference(gray)
            count += 1
            pixels += w*h
            updates += reader.updated
        rows.append(dict(app=case["app"], frames=count, pixels=pixels, updated=updates))
    return rows


def measure(parent, trial, kit, archives, output):
    sources = dict(parent=parent, trial=trial)
    def run(mode, source):
        cmd = [sys.executable, str(Path(__file__).resolve()), mode, str(source), str(kit), str(archives)]
        return json.loads(subprocess.check_output(cmd))
    evidence = run("evidence", trial)
    runs = {lane:[] for lane in LANES}
    for i in range(7):
        for lane in LANES[::1 if i % 2 == 0 else -1]:
            runs[lane].append(run("clock", sources[lane]))
    summary = {}
    for case in CASES:
        controls = evidence[case].pop("controls")
        samples = {}
        for lane in LANES:
            assert all(obs[case]["controls"] == controls for obs in runs[lane])
            samples[lane] = [sum(obs[case]["ns"]) / 1e6 for obs in runs[lane]]
        old, new = [median(samples[lane]) for lane in LANES]
        record = evidence[case]
        summary[case] = dict(matched=len(controls), tools=dict(Counter(x[0] for x in controls)),
                             medians_ms=dict(parent=old, trial=new), reduction=1-new/old,
                             measured_fraction=record["updated"]/record["pixels"], samples_ms=samples,
                             masks=record["masks"], updated=record["updated"], pixels=record["pixels"])
    output.mkdir()
    (output/"summary.json").write_text(json.dumps(summary, indent=2)+"\n")
    (output/"evidence.json").write_text(json.dumps(evidence,separators=(",",":"))+"\n")
    print(json.dumps(summary,indent=2))


if __name__ == "__main__":
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest="mode",required=True)
    for mode in ("clock","evidence","editors","compare"):
        s=sub.add_parser(mode)
        for name in (("parent","trial","kit","archives","output") if mode=="compare" else ("source","kit","archives")):
            s.add_argument(name,type=Path)
    args=p.parse_args()
    if args.mode=="compare":
        measure(args.parent,args.trial,args.kit,args.archives,args.output)
    else:
        source_path(args.source,args.kit)
        if args.mode=="editors":
            print(json.dumps(editors()))
        else:
            print(json.dumps((timings if args.mode=="clock" else evidence)(args.archives),separators=(",",":")))
