"""Verify the film clock and compare each photographed pair with the organizer's JPEG."""
import argparse
from io import BytesIO
import json
from pathlib import Path
import subprocess
import tarfile

from PIL import Image, ImageChops, ImageStat


def verify(folder):
    replay = folder / "fresh-shuffle.mp4"
    first = json.loads((folder / "game-film.json").read_bytes())
    matches = json.loads((folder / "pictured-pairs.json").read_bytes())["matches"]
    stream, = json.loads(subprocess.check_output(["ffprobe", "-v", "error", "-select_streams", "v:0",
        "-show_entries", "stream=nb_frames,duration,width,height,avg_frame_rate", "-of", "json", str(replay)]))["streams"]
    count = int(stream["nb_frames"])
    assert (stream["width"], stream["height"], stream["avg_frame_rate"]) == (840, 700, "20/1")
    assert count == first["frames"] and float(stream["duration"]) == count/20 == first["duration_s"]
    ticks = {1, count} | {m[k] for m in matches for k in ("both_faces", "both_vacant")}
    with tarfile.open(folder / "fresh-card-inputs.tar.gz") as archive:
        packets = json.load(archive.extractfile("pictures.json"))
        clock = {round(t*20):k for p in packets for t,k in p["recent"]}
        assert sorted(clock) == list(range(1,count+1))
        for tick in sorted(ticks):
            original = Image.open(archive.extractfile("pictures/" + clock[tick] + ".jpg")).convert("RGB")
            encoded = subprocess.check_output(["ffmpeg", "-v", "error", "-i", str(replay), "-vf", f"select=eq(n\\,{tick-1})",
                                             "-frames:v", "1", "-f", "image2pipe", "-vcodec", "png", "-"])
            restored = Image.open(BytesIO(encoded)).convert("RGB")
            errors = ImageStat.Stat(ImageChops.difference(restored, original)).mean
            assert max(errors) < 8, (tick, errors)
    print(f"Verified {count} pictures at 20 Hz and {len(ticks)} original pictured moments.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    verify(parser.parse_args().folder)
