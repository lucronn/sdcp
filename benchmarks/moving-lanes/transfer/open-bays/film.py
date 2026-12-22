"""Show the first May runs together at their original game speed."""
from argparse import ArgumentParser
from importlib.util import module_from_spec, spec_from_file_location
import json
from pathlib import Path
import subprocess

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
spec = spec_from_file_location("crossing_film", HERE.parent / "multiple-frogs/film.py")
original_film = module_from_spec(spec)
spec.loader.exec_module(original_film)


def render(earlier, revised, outcome, output):
    pair = json.loads((HERE / "may.json").read_bytes())["may"]
    games = [original_film.Game(path, arrivals=pair[role]["route"]["arrivals"])
             for role, path in (("earlier", earlier), ("revised", revised))]
    final = json.loads(outcome.read_bytes())
    assert final["win_text_confirmed"] and final["path_confirmed"]
    games[1].arrivals.append(final["finish_frame"])
    assert [len(game.arrivals) for game in games] == [3, 5]
    title = ImageFont.truetype(str(original_film.FONTS / "dm-sans-bold.ttf"), 32)
    label = ImageFont.truetype(str(original_film.FONTS / "dm-sans.ttf"), 23)
    sections = [
        (216, 256, "Both players land the first frog"),
        (963, 1012, "Three frogs home. Two bays left."),
        (1198, 1261, "The revised player reaches the far-left bay"),
        (1446, 1532, "The fifth frog reaches the last open bay"),
    ]
    command = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "1200x560",
               "-r", "20", "-i", "-", "-an", "-c:v", "libx264", "-crf", "18", "-pix_fmt", "yuv420p",
               "-movflags", "+faststart", str(output)]
    with subprocess.Popen(command, stdin=subprocess.PIPE) as encoder:
        for index, (start, end, heading) in enumerate(sections, 1):
            for frame in range(start, end + 1):
                page = Image.new("RGB", (1200, 560), "#131c22")
                draw = ImageDraw.Draw(page)
                draw.text((24, 9), heading, font=title, fill="#f9f7ee")
                for game, x, name in zip(games, (24, 608), ("Earlier player", "Revised steering")):
                    count = sum(f <= frame for f in game.arrivals)
                    draw.text((x, 60), name, font=label, fill="#edf1ed")
                    draw.text((x + 568, 60), f"{count} / 5 home", font=label, fill="#a2edbd", anchor="ra")
                    page.paste(game.picture(frame), (x, 101))
                draw.text((24, 517), f"Game clock   {frame / 20:.2f} s", font=label, fill="#edf1ed")
                draw.text((1176, 517), f"Excerpt {index} of 4  ·  real time", font=label, fill="#b5c7cb", anchor="ra")
                encoder.stdin.write(page.tobytes())
        encoder.stdin.close()
        if encoder.wait():
            raise RuntimeError("Video encoding failed")


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    for name in ("earlier", "revised", "outcome", "output"):
        parser.add_argument(name, type=Path)
    render(**vars(parser.parse_args()))
