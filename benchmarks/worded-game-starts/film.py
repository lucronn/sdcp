"""Play every second original picture from each paired game, at twice game speed."""
from functools import lru_cache
from pathlib import Path
import subprocess

from PIL import Image, ImageDraw, ImageFont, ImageOps
from results import Episode, HERE, read


def font(size, bold=False):
    return ImageFont.truetype(str(HERE.parents[1] / "site/fonts" /
                                  ("dm-sans-bold.ttf" if bold else "dm-sans.ttf")), size)


def event_text(game, score, t):
    if game == "blocks" and score["first_placement_s"] and t >= score["first_placement_s"]:
        return "First piece landed"
    if game == "bricks" and score["first_confirmed_brick_loss_s"] and t >= score["first_confirmed_brick_loss_s"]:
        return "Brick removed"
    if score["verified_movement_s"] and t >= score["verified_movement_s"]:
        return "Piece moving" if game == "blocks" else "Ball moving"
    if any(at <= t for at in score["start_requests_s"]):
        return "Space requested"
    return "Waiting to start"


def render(destination):
    ids, scores = read(HERE / "identity.json"), read(HERE / "results.json")
    ink, muted, panel = "#f2f4f8", "#b8c6d5", "#233447"
    title, caption, label, small = font(43,True),font(24),font(26,True),font(20)
    command = ["ffmpeg","-y","-loglevel","error","-f","rawvideo","-pix_fmt","rgb24",
               "-s","1280x720","-r","20","-i","-","-an","-c:v","libx264","-preset",
               "veryfast","-crf","19","-pix_fmt","yuv420p","-movflags","+faststart",str(destination)]
    with subprocess.Popen(command, stdin=subprocess.PIPE) as movie:
        try:
            for game, name, brief, region in (
                ("blocks","Tetris","The space bar begins a new game.",(152,31,872,710)),
                ("bricks","Breakout","From the title screen, start with Space.",(185,12,840,499))):
                episodes = {role: Episode(HERE / (game+"-"+role),ids[role]) for role in ("installed","trial")}
                background = Image.new("RGB",(1280,720),"#142131")
                draw = ImageDraw.Draw(background)
                draw.text((48,26),f"Can the agent start {name}?",font=title,fill=ink)
                draw.text((49,88),f'Both players got the same instruction. “{brief}”',font=caption,fill=muted)
                for x, nameplate in ((42,"Original player"),(654,"Revised player")):
                    draw.rounded_rectangle((x,152,x+584,640),radius=16,fill=panel)
                    draw.text((x+20,169),nameplate,fill=ink,font=label)
                draw.text((48,665),"Organizer practice  ·  original game pictures  ·  2× playback",fill=muted,font=small)

                @lru_cache(maxsize=64)
                def panel_image(role, key):
                    image = episodes[role].image(key).crop(region)
                    return ImageOps.contain(image,(554,369),Image.Resampling.LANCZOS)

                for frame in range(2, 597, 2):
                    scene = background.copy()
                    face = ImageDraw.Draw(scene)
                    for x, (role, episode) in zip((42,654), episodes.items(),strict=True):
                        t, key = frame/20, episode.by_frame.get(frame)
                        if key is None:
                            face.text((x+292,400),"No recorded picture",anchor="mm",font=label,fill=muted)
                            continue
                        view = panel_image(role,key)
                        scene.paste(view,(x+(584-view.width)//2,222+(369-view.height)//2))
                        face.text((x+20,601),event_text(game,scores[game][role],t),font=small,fill="#f4d599")
                    face.text((1232,665),f"Game time  {t:.1f} s",anchor="ra",font=small,fill=muted)
                    movie.stdin.write(scene.tobytes())
        finally:
            movie.stdin.close()
        if movie.wait():
            raise RuntimeError("Video encoding failed")


if __name__ == "__main__":
    render(HERE / "starting-two-games.mp4")
