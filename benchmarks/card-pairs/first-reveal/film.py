"""Render and verify the live board pictures surrounding the first change and final matches."""

import argparse
from io import BytesIO
import json
from pathlib import Path
import subprocess
import tarfile
from tempfile import TemporaryDirectory

from PIL import Image, ImageChops, ImageDraw, ImageFont, ImageStat

from audit import HERE, assemble, base_for, read

SIZE = (1008, 500)
PANELS = ((14, 58, 494, 458), (514, 58, 994, 458))
FONTS = HERE.parents[2] / "site/fonts"


class Feed:
    def __init__(self, name, work, result, folder, base):
        full = work / (name + ".tar")
        files, packets = assemble(folder, base, full)
        self.clock = {round(t * 20): key for p in packets for t, key in p["recent"]}
        assert sorted(self.clock) == list(range(1, 1197))
        with tarfile.open(full) as bundle:
            self.jpegs = {
                Path(m.name).stem: bundle.extractfile(m).read()
                for m in bundle
                if m.isfile() and m.name.startswith("pictures/")
            }
        turns = [json.loads(line) for line in files["turns.jsonl"].splitlines()]
        self.clicks = []
        for move, following in zip(turns, turns[1:]):
            if move["tool"] == "click":
                ack = following["previous"]
                assert ack["ok"] and ack["tool"] == "click"
                self.clicks.append((ack["run_frame"], move["params"]))
        self.matches = [m["both_vacant"] for m in result["games"][name]["matches"]]
        self.cached = self.picture = None

    def image(self, tick):
        key = self.clock[tick]
        if self.cached != key:
            with Image.open(BytesIO(self.jpegs[key])) as image:
                self.picture = image.convert("RGB").resize(
                    (480, 400), Image.Resampling.LANCZOS
                )
            self.cached = key
        return self.picture


def original_game(name):
    return HERE / name, base_for(name)


def film(
    make,
    *,
    movie=HERE / "card-turns.mp4",
    source_for=original_game,
    parent_title="Released notebook",
    trial_title="Two-picture trial",
    highlighted_choice=None,
):
    study = movie.parent
    data = read(study / "results.json")
    title = ImageFont.truetype(str(FONTS / "barlow-semibold.ttf"), 24)
    small = ImageFont.truetype(str(FONTS / "dm-sans-bold.ttf"), 16)
    frame = 0
    scenes = []
    enc = None
    if make:
        enc = subprocess.Popen(
            [
                "ffmpeg",
                "-v",
                "error",
                "-y",
                "-f",
                "rawvideo",
                "-pix_fmt",
                "rgb24",
                "-s",
                "1008x500",
                "-r",
                "20",
                "-i",
                "-",
                "-an",
                "-c:v",
                "libx264",
                "-preset",
                "fast",
                "-crf",
                "18",
                "-pix_fmt",
                "yuv420p",
                "-movflags",
                "+faststart",
                str(movie),
            ],
            stdin=subprocess.PIPE,
        )
    try:
        with TemporaryDirectory() as tmp:
            for board in data["boards"]:
                feeds = [
                    Feed(name, Path(tmp), data, *source_for(name))
                    for name in ("parent-" + board, "trial-" + board)
                ]
                change = data["boards"][board]["first_different_control"]
                first = change["frame"] if change else 84
                returns = {
                    role: data["games"][role + "-" + board]["chooser_return"]
                    for role in ("parent", "trial")
                }
                last = max([first] + [tick for feed in feeds for tick in feed.matches])
                ending = max(
                    [last]
                    + [round(item["seconds"] * 20) for item in returns.values() if item]
                )
                windows = [
                    (
                        "First different move" if change else "Opening moves",
                        max(1, first - 40),
                        min(1196, first + 75),
                    ),
                    (
                        "Return to the deck chooser"
                        if any(returns.values())
                        else "Last confirmed pairs",
                        max(1, ending - 130),
                        min(1196, ending + 24),
                    ),
                ]
                location = data["boards"][board]["first_different_card"]
                if location:
                    left, right = sorted(
                        round(location[k] * 20) for k in ("parent_s", "trial_s")
                    )
                    windows.insert(
                        1,
                        (
                            "First different card",
                            max(1, left - 20),
                            min(1196, right + 45),
                        ),
                    )
                if highlighted_choice and highlighted_choice[0] == board:
                    _, board_click, description = highlighted_choice
                    picks = [feed.clicks[board_click] for feed in feeds]
                    assert picks[0][1] == picks[1][1]
                    left, right = sorted(tick for tick, _ in picks)
                    windows.insert(
                        1, (description, max(1, left - 28), min(1196, right + 45))
                    )
                for label, start, end in windows:
                    scenes.append(
                        dict(
                            shuffle=board,
                            scene=label,
                            movie_s=frame / 20,
                            game_start_s=start / 20,
                            game_end_s=end / 20,
                        )
                    )
                    for tick in range(start, end + 1):
                        check = tick in (start, (start + end) // 2, end, first, last)
                        if make or check:
                            canvas = Image.new("RGB", SIZE, "#f6f3ed")
                            pen = ImageDraw.Draw(canvas)
                            for i, (box, feed) in enumerate(
                                zip(PANELS, feeds, strict=True)
                            ):
                                x, y, right, _ = box
                                canvas.paste(feed.image(tick), (x, y))
                                for applied, click in feed.clicks:
                                    if 0 <= tick - applied < 8:
                                        cx, cy = (
                                            x + round(click["x"] * 480 / 840),
                                            y + round(click["y"] * 400 / 700),
                                        )
                                        pen.ellipse(
                                            (cx - 13, cy - 13, cx + 13, cy + 13),
                                            outline="white",
                                            width=4,
                                        )
                                        pen.ellipse(
                                            (cx - 12, cy - 12, cx + 12, cy + 12),
                                            outline="#007c74",
                                            width=2,
                                        )
                                pen.text(
                                    (x, 14),
                                    (parent_title, trial_title)[i],
                                    font=title,
                                    fill="#152d33",
                                )
                                pen.text(
                                    (right, 27),
                                    f"{sum(m <= tick for m in feed.matches)} / 5 verified",
                                    font=small,
                                    anchor="rm",
                                    fill="#00685b",
                                )
                            pen.text(
                                (14, 468),
                                f"Shuffle {board.upper()}   ·   {label}",
                                font=small,
                                fill="#33424c",
                            )
                            pen.text(
                                (994, 468),
                                f"Game time   {tick / 20:.2f} s",
                                font=small,
                                anchor="ra",
                                fill="#33424c",
                            )
                            if make:
                                enc.stdin.write(canvas.tobytes())
                            else:
                                png = subprocess.check_output(
                                    [
                                        "ffmpeg",
                                        "-v",
                                        "error",
                                        "-i",
                                        str(movie),
                                        "-vf",
                                        "select=eq(n\\,%d)" % frame,
                                        "-frames:v",
                                        "1",
                                        "-vcodec",
                                        "png",
                                        "-f",
                                        "image2pipe",
                                        "-",
                                    ]
                                )
                                with Image.open(BytesIO(png)) as actual:
                                    for panel in PANELS:
                                        diff = ImageChops.difference(
                                            canvas.crop(panel),
                                            actual.convert("RGB").crop(panel),
                                        )
                                        assert max(ImageStat.Stat(diff).mean) < 7, (
                                            frame,
                                            panel,
                                        )
                        frame += 1
    finally:
        if enc:
            enc.stdin.close()
            if enc.wait():
                raise RuntimeError("The comparison movie could not be encoded")
    (stream,) = json.loads(
        subprocess.check_output(
            [
                "ffprobe",
                "-v",
                "error",
                "-select_streams",
                "v:0",
                "-show_entries",
                "stream=width,height,avg_frame_rate,nb_frames",
                "-of",
                "json",
                str(movie),
            ]
        )
    )["streams"]
    assert (
        stream["width"],
        stream["height"],
        stream["avg_frame_rate"],
        int(stream["nb_frames"]),
    ) == (*SIZE, "20/1", frame)
    story = dict(seconds=frame / 20, frames=frame, scenes=scenes)
    if make:
        (study / "film.json").write_text(json.dumps(story, indent=2) + "\n")
    else:
        assert read(study / "film.json") == story
    print(story)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--render", action="store_true")
    film(parser.parse_args().render)
