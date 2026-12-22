"""Show both March finishes on the same game clock using the archived cameras."""
from argparse import ArgumentParser
from importlib.util import module_from_spec, spec_from_file_location
import json
from pathlib import Path
import subprocess

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
spec = spec_from_file_location("frog_camera", HERE.parents[1] / "multiple-frogs/film.py")
camera = module_from_spec(spec)
spec.loader.exec_module(camera)


def render(earlier, revised, output, result):
    old = json.loads((HERE.parents[1] / "river-edges/full-clock/result.json").read_bytes())
    new = json.loads(result.read_bytes())
    final = new["winning_landing"]
    assert final["path_confirmed"] and final["win_text_confirmed"]
    games = []
    for directory, report in [(earlier, old), (revised, new)]:
        ticks = [item["frame"] for item in report["observed_bay_changes"] if item["bays"]]
        games.append((camera.Game(directory, arrivals=[]), ticks))
    changed = new["control_comparison"]["first_difference"]["frame"]
    loss = next(b["frame"] for b in old["banner_transitions"] if b["kind"] == "Game Over")
    fourth = old["continuous_arrivals_before_first_banner"][3]["finish_frame"]
    win = final["occupied_frame"]
    scenes = [
        (fourth, -32, 25, "Four frogs home. One bay left."),
        (changed, -24, 44, "Same picture. The first different move."),
        (win, -47, 31, "The revised player brings the fifth frog home."),
        (loss, -39, 23, "The earlier player runs out of river."),
    ]
    title = ImageFont.truetype(str(camera.FONTS / "dm-sans-bold.ttf"), 31)
    small = ImageFont.truetype(str(camera.FONTS / "dm-sans.ttf"), 23)
    cmd = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
           "-s", "1200x560", "-r", "20", "-i", "-", "-an", "-c:v", "libx264",
           "-threads", "2", "-crf", "18", "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(output)]
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as video:
        for index, (center, start, stop, heading) in enumerate(scenes, 1):
            for tick in range(center + start, center + stop + 1):
                page = Image.new("RGB", (1200, 560), "#131c22")
                draw = ImageDraw.Draw(page)
                draw.text((24, 10), heading, font=title, fill="#f9f7ee")
                for (game, arrivals), x, label in zip(games, (24, 608), ("Earlier player", "Revised steering")):
                    draw.text((x, 61), label, font=small, fill="#edf1ed")
                    draw.text((x+568, 61), f"{sum(f <= tick for f in arrivals)} / 5 home",
                              anchor="ra", font=small, fill="#a2edbd")
                    page.paste(game.picture(tick), (x, 101))
                draw.text((24, 518), f"Game clock   {tick / 20:.2f} s", font=small, fill="#edf1ed")
                draw.text((1176, 518), f"Excerpt {index} of 4  ·  real time", anchor="ra", font=small, fill="#b5c7cb")
                video.stdin.write(page.tobytes())
        video.stdin.close()
        if video.wait():
            raise RuntimeError("Could not encode the March comparison")


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    for key in ("earlier", "revised", "output"):
        parser.add_argument(key, type=Path)
    parser.add_argument("--result", type=Path, default=HERE / "result.json")
    render(**vars(parser.parse_args()))
