"""Play the same instants of the two original Linux cameras on all four boards."""

import argparse
from bisect import bisect_left
from functools import lru_cache
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import subprocess

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from measure import Game, HERE, load
from pair import BOARDS

WIDTH, HEIGHT, FPS = 1080, 736, 10
SIDE, TOP = (500, 516), 113
LEFT = (28, 552)
CROP = (145, 70, 775, 720)
FILM = HERE / "four-linux-boards.mp4"


@lru_cache(maxsize=12)
def font(size, bold=False):
    return ImageFont.truetype(str(HERE.parents[2] / "site/fonts" /
                                  ("dm-sans-bold.ttf" if bold else "dm-sans.ttf")), size)


class Camera:
    def __init__(self, folder):
        self.game = Game(folder)
        self.score = load(folder / "score.json")

    @lru_cache(maxsize=120)
    def image(self, key):
        with Image.open(BytesIO(self.game.jpegs[key])) as original:
            return original.convert("RGB").crop(CROP).resize(SIDE, Image.Resampling.LANCZOS)

    def at(self, tick):
        return self.image(self.game.clock[tick])


def scene(letter, start, folders=None):
    folders = folders or ([HERE / host / "f/trial" for host in ("mac", "linux")] if letter == "cross"
               else [HERE / "linux" / letter / role for role in ("release", "trial")])
    cameras = [Camera(folder) for folder in folders]
    shared = sorted(set(cameras[0].game.clock) & set(cameras[1].game.clock))
    ticks = set(shared[::20])
    wins = [c.score["win_tick"] for c in cameras if c.score["win_tick"] is not None]
    for tick in wins:
        if tick <= shared[-1]:
            ticks.add(shared[bisect_left(shared, tick)])
    ticks = sorted(ticks) + [shared[-1]] * 20
    first_win = next((start+i for i,t in enumerate(ticks) if wins and t >= min(wins)), None)
    return cameras, ticks, dict(board=letter, start_s=start/FPS, end_s=(start+len(ticks))/FPS,
        first_win_in_film_s=first_win/FPS if first_win is not None else None)


def paint(name, cameras, tick, last, titles=None):
    im = Image.new("RGB", (WIDTH, HEIGHT), "#152628")
    draw = ImageDraw.Draw(im)
    cross = name == "cross"
    title = "Same notebook, two computers" if cross else "Four unseen minefields"
    board = "F" if cross else name.upper()
    if titles:
        title = titles[0]
    draw.text((28,14), title, font=font(34,True), fill="#f7f6ec")
    draw.text((1052,24), f"Board {board}   ·   {tick/20:.1f} game seconds",
              anchor="ra", font=font(21), fill="#bdd9cd")
    labels = ("Mac", "Linux") if cross else ("Released player","Flag-button candidate")
    if titles:
        labels = titles[1:]
    for x, camera, role in zip(LEFT,cameras,labels,strict=True):
        draw.text((x,74), role, font=font(24,True), fill="#f7f6ec")
        im.paste(camera.at(tick), (x,TOP))
        if last:
            score=camera.score
            count=score["final_open"]
            draw.text((x,647), f"{count} of 80 safe squares" if count is not None else "Final board unreadable",
                      font=font(24,True), fill="#f7f6ec")
            end=(f"Win pictured at {score['win_seconds']:.1f} s" if score["win_tick"] else "No pictured win")
            if score["loss_seconds"] is not None:
                end = f"Game over at {score['loss_seconds']:.1f} s"
            draw.text((x,684),end,font=font(20),fill="#c8dace")
    if not last:
        note = "Same seed and game clock   ·   10× playback"
        draw.text((28,662), note,
                  font=font(22),fill="#c8dace")
    return im


def main(check, *, locations=None, movie=FILM, headings=None):
    scenes = []
    start = 0
    locations = locations or dict.fromkeys(("cross", *BOARDS))
    for name, paths in locations.items():
        cameras, ticks, meta = scene(name,start,paths)
        scenes.append((name,cameras,ticks,meta))
        start += len(ticks)
    if not check:
        cmd=["ffmpeg","-loglevel","error","-y","-f","rawvideo","-pix_fmt","rgb24","-s",f"{WIDTH}x{HEIGHT}",
             "-r",str(FPS),"-i","-","-an","-c:v","libx264","-threads","2","-crf","17","-pix_fmt","yuv420p",
             "-movflags","+faststart",str(movie)]
        with subprocess.Popen(cmd,stdin=subprocess.PIPE) as proc:
            for name,cameras,ticks,meta in scenes:
                for tick in ticks:
                    proc.stdin.write(paint(name,cameras,tick,tick==ticks[-1],headings.get(name) if headings else None).tobytes())
            proc.stdin.close()
            if proc.wait(): raise RuntimeError("FFmpeg failed")
    count=int(subprocess.check_output(["ffprobe","-v","error","-select_streams","v:0","-show_entries",
        "stream=nb_frames","-of","csv=p=0",str(movie)]))
    assert count == start
    checked=0
    for _,cameras,ticks,meta in scenes:
        indices={0,len(ticks)//2,len(ticks)-1}
        if meta["first_win_in_film_s"] is not None:
            indices.add(round(FPS*(meta["first_win_in_film_s"]-meta["start_s"])))
        for i in sorted(indices):
            frame=round(meta["start_s"]*FPS)+i
            raw=subprocess.check_output(["ffmpeg","-v","error","-ss",str(frame/FPS),"-i",str(movie),
                "-frames:v","1","-f","rawvideo","-pix_fmt","rgb24","-"])
            image=np.frombuffer(raw,np.uint8).reshape(HEIGHT,WIDTH,3).astype(np.int16)
            for x,camera in zip(LEFT,cameras,strict=True):
                shot=image[TOP:TOP+SIDE[1],x:x+SIDE[0]]
                assert np.abs(shot-np.asarray(camera.at(ticks[i]))).mean()<4
                checked+=1
    report=dict(sha256=sha256(movie.read_bytes()).hexdigest(),duration_s=count/FPS,
        checked_camera_regions=checked,scenes=[s[-1] for s in scenes])
    if check:
        assert load(movie.parent/"film.json")==report
    else:
        (movie.parent/"film.json").write_text(json.dumps(report,indent=2)+"\n")
    print(report)


if __name__ == "__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--check",action="store_true")
    main(p.parse_args().check)
