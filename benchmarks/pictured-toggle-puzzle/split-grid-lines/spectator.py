"""Archive the pictured board and move counter, then render the public viewer at real speed."""
import argparse
from bisect import bisect_right
from hashlib import sha256
from io import BytesIO
import json
import math
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
import tarfile

from PIL import Image, ImageDraw, ImageFont


def pack(source, viewport, output, endpoints=False):
    boxes = json.loads(viewport.read_bytes())
    board, status = boxes["board"], boxes["status"]
    x, y = min(board[0], status[0])-16, board[1]-14
    right = max(board[0]+board[2], status[0]+status[2])+16
    bottom = status[1]+status[3]+14
    rows = [json.loads(line) for line in (source / "frames.jsonl").read_bytes().splitlines()]
    assert len(rows) >= 2
    archive = {"crop": [x, y, right, bottom], "viewport": boxes, "frames": []}
    if endpoints:
        assert all(a["run_id"] == b["run_id"] and a["seq"] < b["seq"] and
                   int(a["captured_ns"]) < int(b["captured_ns"]) for a, b in zip(rows, rows[1:]))
        archive["recorded_frames"] = len(rows)
        rows = [rows[0], rows[-1]]
    with TemporaryDirectory() as scratch:
        target = Path(scratch)
        for i, row in enumerate(rows):
            if i:
                assert row["run_id"] == rows[i-1]["run_id"] and row["seq"] > rows[i-1]["seq"]
                assert int(row["captured_ns"]) > int(rows[i-1]["captured_ns"])
            original = (source / row["file"]).read_bytes()
            with Image.open(BytesIO(original)) as image:
                assert (image.width, image.height) == (row["pixel_width"], row["pixel_height"])
                assert 0 <= x < right <= image.width and 0 <= y < bottom <= image.height
                cropped = BytesIO()
                image.convert("RGB").crop((x, y, right, bottom)).save(cropped, format="PNG")
            photo = cropped.getvalue()
            digest = sha256(photo).hexdigest()
            name = target / (digest + ".png")
            if not name.exists():
                name.write_bytes(photo)
            archive["frames"].append({"ns": int(row["captured_ns"]), "seq": row["seq"], "crop": digest,
                                      "source_jpeg": sha256(original).hexdigest()})
        (target / "sequence.json").write_text(json.dumps(archive, indent=2) + "\n")
        with tarfile.open(output, "w:xz", preset=2) as tape:
            for path in sorted(target.iterdir()):
                tape.add(path, arcname=path.name, recursive=False)


def read_archive(source):
    photos = {}
    sequence = None
    with tarfile.open(source, "r|xz") as tape:
        for entry in tape:
            data = tape.extractfile(entry).read()
            if entry.name == "sequence.json":
                sequence = json.loads(data)
                continue
            digest = sha256(data).hexdigest()
            assert entry.name == digest + ".png" and digest not in photos
            photos[digest] = data
    assert sequence and {r["crop"] for r in sequence["frames"]} == set(photos)
    return sequence, photos


def render(source, output):
    archive, pictures = read_archive(source)
    rows = archive["frames"]
    status = archive["viewport"]["status"]
    visible_height = status[1] + status[3] - archive["crop"][1]
    times = [(r["ns"]-rows[0]["ns"])/1e9 for r in rows]
    font = ImageFont.load_default(size=22)
    size = (720, 760)
    cmd = ["ffmpeg", "-nostdin", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
           "-s", "720x760", "-r", "20", "-i", "pipe:0", "-an", "-c:v", "libx264",
           "-threads", "2", "-pix_fmt", "yuv420p", "-crf", "20", "-preset", "fast",
           "-movflags", "+faststart", str(output)]
    process = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    previous = None
    try:
        for i in range(math.ceil(times[-1]*20)+1):
            frame = rows[bisect_right(times, i/20)-1]["crop"]
            if previous != frame:
                data = pictures[frame]
                with Image.open(BytesIO(data)) as crop:
                    crop = crop.convert("RGB").crop((0, 0, crop.width, visible_height))
                    factor = min((size[0]-40)/crop.width, (size[1]-68)/crop.height)
                    scaled = crop.resize((round(crop.width*factor), round(crop.height*factor)),
                                         Image.Resampling.LANCZOS)
                page = Image.new("RGB", size, "#f3f2ed")
                ImageDraw.Draw(page).text((22, 14), "SDCP playing Flip  /  Live VM recording",
                                          fill="#1c2423", font=font)
                page.paste(scaled, ((size[0]-scaled.width)//2, 51))
                current = page.tobytes()
                previous = frame
            process.stdin.write(current)
    finally:
        process.stdin.close()
    if process.wait():
        raise RuntimeError("FFmpeg could not encode the viewer recording")
    return {"frames": len(rows), "different_crops": len(pictures), "seconds": round(times[-1], 2)}


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    commands = cli.add_subparsers(dest="command", required=True)
    for name, fields in (("pack", ("source", "viewport", "output")), ("render", ("source", "output"))):
        options = commands.add_parser(name)
        for key in fields:
            options.add_argument(key, type=Path)
        if name == "pack":
            options.add_argument("--endpoints", action="store_true", help="Retain only the opening and final pictures")
    args = vars(cli.parse_args())
    if args.pop("command") == "pack":
        pack(**args)
    else:
        print(json.dumps(render(**args), indent=2))
