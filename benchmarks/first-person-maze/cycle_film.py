"""Play two consecutive laps from the original organizer film and check every frame between decisions."""
from argparse import ArgumentParser
from bisect import bisect_right
import json
from pathlib import Path
import subprocess

from PIL import Image, ImageDraw, ImageFont

from distant_step import journal
from survey_review import photo


def render(game, measurement, output):
    period = measurement["cycle"]["period"]
    start = round(20 * period["first_seconds"])
    step = 4 * period["decisions"]
    _, turns, _, frames = journal(game)
    decisions = [t["frame"] for t in turns]
    font = Path(__file__).resolve().parents[2] / "site/fonts/dm-sans.ttf"
    heading, label, small = [ImageFont.truetype(str(font), size) for size in (34, 23, 19)]
    shade, white, mint = "#15262a", "#f4f3ef", "#b7e7cc"
    args = ["ffmpeg", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
            "-s", "1000x620", "-r", "20", "-i", "-", "-an", "-c:v", "libx264", "-threads", "2",
            "-crf", "18", "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(output)]
    with subprocess.Popen(args, stdin=subprocess.PIPE) as encoder:
        for offset in range(step):
            page = Image.new("RGB", (1000, 620), shade)
            pen = ImageDraw.Draw(page)
            pen.text((25, 10), f"One maze lap, repeated {period['complete_repetitions']} times", font=heading, fill=white)
            retained = []
            moves = []
            for x, tick, name in ((26, start + offset, "First lap"), (514, start + offset + step, "Next lap")):
                pen.text((x, 71), f"{name}  ·  {tick/20:.2f} s", font=label, fill=mint)
                with photo(game, frames[tick]) as source:
                    retained.append(source.crop((200,160,800,680)).tobytes())
                    panel = source.crop((200,80,800,680)).resize((458,458), Image.Resampling.LANCZOS)
                    page.paste(panel, (x, 107))
                turn = turns[bisect_right(decisions, tick)-1]
                moves.append((turn["tool"], turn["params"]))
            assert retained[0] == retained[1] and moves[0] == moves[1], offset
            pen.text((26, 578), f"Same controls and playfield pixels in all {step} paired frames. The timer keeps going.",
                     font=small, fill=white)
            encoder.stdin.write(page.tobytes())
        encoder.stdin.close()
        if encoder.wait():
            raise RuntimeError("Video encoding failed")
    return {"archive_sha256": measurement["archive_sha256"], "first_frame": start,
            "second_frame": start+step, "verified_frame_pairs": step, "seconds": step/20,
            "compared_crop_xyxy": [200,160,800,680], "native_frames_per_second": 20}


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("game", type=Path)
    cli.add_argument("measurements", type=Path)
    cli.add_argument("output", type=Path)
    args = cli.parse_args()
    print(json.dumps(render(args.game, json.loads(args.measurements.read_bytes())["recovery"], args.output), indent=2))
