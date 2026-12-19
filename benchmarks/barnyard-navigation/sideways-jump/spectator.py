"""Retain the game area from a consecutive public viewer recording, at the original times."""

from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import subprocess
import sys
import tarfile

from PIL import Image


def archive(folder, destination):
    frames = [json.loads(line) for line in (folder / "frames.jsonl").read_text().splitlines()]
    saved = {}
    rows = []
    source_cache = {}
    for frame in frames:
        jpeg = (folder / frame["file"]).read_bytes()
        source_hash = sha256(jpeg).digest()
        if source_hash not in source_cache:
            with Image.open(BytesIO(jpeg)) as image:
                assert image.size == (1280, 800)
            game = subprocess.run(
                ["jpegtran", "-copy", "none", "-crop", "1280x720+0+80"],
                input=jpeg,
                capture_output=True,
                check=True,
            ).stdout
            digest = sha256(game).hexdigest()
            source_cache[source_hash] = digest
            saved[digest] = game
        assert frame["run_id"] == frames[0]["run_id"]
        seq, ns = int(frame["seq"]), int(frame["captured_ns"])
        assert not rows or (seq > rows[-1]["seq"] and ns > rows[-1]["ns"])
        rows.append(dict(seq=seq, ns=ns, picture=source_cache[source_hash]))
    report = dict(crop_xywh=[0, 80, 1280, 720], source="public SDCP desktop viewer", frames=rows)
    with tarfile.open(destination, "x:xz", preset=3) as tape:

        def store(name, data):
            info = tarfile.TarInfo(name)
            info.size = len(data)
            tape.addfile(info, BytesIO(data))

        store("frames.json", json.dumps(report, separators=(",", ":")).encode())
        for digest, game in saved.items():
            store("game/" + digest + ".jpg", game)
    print(len(rows), "frames,", len(saved), "different pictures")


def read(archive):
    pictures = {}
    with tarfile.open(archive, "r|xz") as tape:
        for item in tape:
            data = tape.extractfile(item).read()
            if item.name == "frames.json":
                report = json.loads(data)
            else:
                digest = sha256(data).hexdigest()
                assert item.name == "game/" + digest + ".jpg"
                pictures[digest] = data
    rows = report["frames"]
    assert len(rows) > 1 and report["crop_xywh"] == [0, 80, 1280, 720]
    assert {r["picture"] for r in rows} == pictures.keys()
    assert all(a["seq"] < b["seq"] and a["ns"] < b["ns"] for a, b in zip(rows, rows[1:]))
    return rows, pictures


if __name__ == "__main__":
    archive(*map(Path, sys.argv[1:]))
