"""Show both July cameras on the same clock before and after the river connects."""
from argparse import ArgumentParser
from importlib.util import module_from_spec, spec_from_file_location
import json
from pathlib import Path
import subprocess

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
spec = spec_from_file_location("frog_camera", HERE.parent / "multiple-frogs/film.py")
camera = module_from_spec(spec)
spec.loader.exec_module(camera)


def render(originals, reports, output):
    old, new = (reports[key] for key in ("earlier","trial"))
    games = [camera.Game(originals / ("full-onward-" + role + "-july"),
                         arrivals=card["continuous_arrivals_before_first_banner"])
             for role, card in (("earlier",old),("trial",new))]
    first, second, third = games[1].arrivals
    assert games[0].arrivals == [first]
    loss = next(b["frame"] for b in old["banner_transitions"] if b["kind"] == "Game Over")
    onto = new["log_alignment"]["next_opportunity"]["first_frog_on_connected_log"]
    board = round(onto["seconds"] * 20)
    scenes = [(first-17, first+16, "Both players get the first frog home."),
              (loss-17, loss+18, "The earlier player runs out of river."),
              (board-24, board+24, "The revised player boards a log with a way forward."),
              (second-35, second+20, "The second frog makes it home."),
              (third-32, third+24, "Three bays filled on the same July course.")]
    title = ImageFont.truetype(str(camera.FONTS / "dm-sans-bold.ttf"), 31)
    label = ImageFont.truetype(str(camera.FONTS / "dm-sans.ttf"), 23)
    with subprocess.Popen(["ffmpeg","-v","error","-y","-f","rawvideo","-pix_fmt","rgb24","-s","1200x560",
                           "-r","20","-i","-","-an","-c:v","libx264","-threads","2","-crf","18",
                           "-pix_fmt","yuv420p","-movflags","+faststart",output], stdin=subprocess.PIPE) as video:
        for start, stop, caption in scenes:
            for tick in range(start, stop+1):
                page = Image.new("RGB",(1200,560),"#131c22")
                pen = ImageDraw.Draw(page)
                pen.text((24,10),caption,font=title,fill="#f9f7ee")
                for game, x, name in zip(games,(24,608),("Earlier player","Checks the next log")):
                    pen.text((x,60),name,font=label,fill="#edf1ed")
                    pen.text((x+568,60), f"{sum(f <= tick for f in game.arrivals)} / 5 home",
                             anchor="ra",font=label,fill="#a2edbd")
                    page.paste(game.picture(tick),(x,101))
                pen.text((24,516),f"Game clock   {tick / 20:.2f} s",font=label,fill="#edf1ed")
                video.stdin.write(page.tobytes())
        video.stdin.close()
        if video.wait():
            raise RuntimeError("July video encoding failed")


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("originals","reports","output"):
        cli.add_argument(name,type=Path)
    args = cli.parse_args()
    render(args.originals,json.loads(args.reports.read_bytes()),args.output)
