"""Compare video stills with the original game pictures, calculated borders and timing chart."""
import argparse
from io import BytesIO
import json
from pathlib import Path
import subprocess

from PIL import Image, ImageChops, ImageStat

from film import camera, results


def verify(study, fonts):
    film = study / "five-border-scans.mp4"
    probe = subprocess.check_output(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                                    "stream=width,height,nb_frames,duration", "-of", "json", str(film)])
    stream, = json.loads(probe)["streams"]
    assert (stream["width"], stream["height"], int(stream["nb_frames"]), float(stream["duration"])) == (1280, 720, 140, 14)
    rows = json.loads((study / "views/scans.json").read_bytes())
    panels = [(i * 1.5 + .5, camera(study, fonts, r)) for i, r in enumerate(rows)] + [(9, results(study, fonts))]
    for seconds, expected in panels:
        raw = subprocess.check_output(["ffmpeg", "-v", "error", "-ss", str(seconds), "-i", str(film), "-frames:v", "1",
                                      "-f", "image2pipe", "-vcodec", "png", "-"])
        actual = Image.open(BytesIO(raw)).convert("RGB")
        diff = ImageChops.difference(expected, actual)
        assert max(ImageStat.Stat(diff).mean) < 6, seconds
        for box in ((48, 224, 623, 625), (656, 224, 1231, 625)):
            assert max(ImageStat.Stat(diff.crop(box)).mean) < 6, (seconds, box)
    print("Verified five original game pictures and their border images, the timing chart and all 14 seconds of the replay.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("study", type=Path)
    parser.add_argument("fonts", type=Path)
    args = parser.parse_args()
    verify(args.study, args.fonts)
