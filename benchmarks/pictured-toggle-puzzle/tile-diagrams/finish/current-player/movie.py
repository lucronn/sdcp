"""Show the real game crops and one forecast recorded before the pointer moved."""

from bisect import bisect_right
from hashlib import sha256
from io import BytesIO
import json
from math import ceil
from pathlib import Path
import subprocess
import sys
import tarfile

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2]))
from verify import board_state

FONT = HERE.parents[4] / "site/fonts"
SIZE, FPS = (1080, 660), 20
INK, MUTED, PAPER, TEAL, LIGHT, DARK = (
    "#18322f",
    "#50605c",
    "#f4f1e7",
    "#196c56",
    "#fffdf6",
    "#4f534e",
)


def load_game():
    with tarfile.open(HERE / "fresh-random/take1.tar.gz") as tape:

        def read(name):
            return tape.extractfile("take1/" + name).read()

        rows = [json.loads(line) for line in read("turns.jsonl").splitlines()]
        predictions = {
            p["frame"]: p
            for p in map(json.loads, read("predictions.jsonl").splitlines())
        }
        images = {}
        for row in rows:
            key = row["image"]
            if key not in images:
                data = read("pictures/" + key + ".jpg")
                assert sha256(data).hexdigest() == key
                images[key] = Image.open(BytesIO(data)).convert("RGB")
        end = Image.open(BytesIO(read("board-after.png"))).convert("RGB")
        return rows, predictions, images, end, json.loads(read("result.json"))


def contents():
    rows, forecasts, images, end, final = load_game()
    clicks = [r for r in rows if "input" in r]
    picked = next(
        i
        for i, r in enumerate(clicks)
        if forecasts[r["frame"]]["calibrated"]
        and forecasts[r["frame"]]["source"] == "diagram"
    )
    row = clicks[picked]
    forecast = forecasts[row["frame"]]
    next_move = clicks[picked + 1]
    assert row["ns"] <= forecast["made_ns"] < int(row["input"]["pointer"]["start_ns"])
    actual = board_state(images[next_move["image"]], 5)
    assert (
        actual == forecast["expected"]
        and (forecast["before"] ^ actual) == forecast["effect"]
    )
    return rows, clicks, images, end, final, (picked, forecast, next_move, actual)


def grid(draw, x, y, bits, marks):
    for index in range(25):
        left, top = x + index % 5 * 31, y + index // 5 * 31
        draw.rectangle(
            (left, top, left + 29, top + 29),
            fill=LIGHT if bits & (1 << index) else DARK,
            outline="#a6aea3",
        )
        if marks & (1 << index):
            draw.rectangle(
                (left + 3, top + 3, left + 26, top + 26), outline="#45aa89", width=3
            )


def render(path):
    rows, clicks, pictures, end, receipt, (picked, forecast, next_move, actual) = (
        contents()
    )
    first = rows[0]["ns"]
    seconds = lambda n: (int(n) - first) / 1e9
    times = [seconds(r["ns"]) for r in rows]
    released = [seconds(r["input"]["up"]["end_ns"]) for r in clicks]
    boundary, finish = seconds(next_move["ns"]), seconds(receipt["final_ns"])
    pause, tail = 3.0, 2.2
    frames = ceil((finish + pause + tail) * FPS)
    fonts = {
        n: ImageFont.truetype(str(FONT / f), n)
        for n, f in [
            (20, "dm-sans.ttf"),
            (22, "dm-sans.ttf"),
            (25, "barlow-semibold.ttf"),
            (34, "barlow-semibold.ttf"),
            (48, "dm-sans-bold.ttf"),
        ]
    }
    outcome = Image.open(HERE / "fresh-random/status-after.png").convert("RGB")
    with subprocess.Popen(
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
            "1080x660",
            "-r",
            str(FPS),
            "-i",
            "pipe:0",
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
            path,
        ],
        stdin=subprocess.PIPE,
    ) as encoder:
        for n in range(frames):
            time = n / FPS
            play = min(time, boundary) if time < boundary + pause else time - pause
            count = bisect_right(released, play)
            complete = play >= finish
            snap = (
                end
                if complete
                else pictures[rows[max(0, bisect_right(times, play) - 1)]["image"]]
            )
            canvas = Image.new("RGB", SIZE, PAPER)
            draw = ImageDraw.Draw(canvas)

            def label(at, s, size=22, fill=INK):
                draw.text(at, s, font=fonts[size], fill=fill, stroke_width=0)

            label((36, 22), "Reading the tiles in Flip", 48)
            label(
                (39, 83),
                "Each square shows which neighbors a click will flip. Light all 25 to finish.",
                22,
                MUTED,
            )
            canvas.paste(snap.resize((444, 444), Image.Resampling.NEAREST), (38, 146))
            label((38, 598), f"{count} of {len(clicks)} physical clicks", 25, TEAL)
            draw.line((515, 143, 515, 610), fill="#c2c8bb", width=2)
            label((550, 139), f"Inside click {picked + 1}", 34)
            label(
                (550, 194),
                f"The tile diagram predicts {forecast['effect'].bit_count()} squares will flip.",
                20,
            )
            if play >= seconds(forecast["made_ns"]):
                label((551, 252), "Predicted", 25)
                grid(draw, 551, 291, forecast["expected"], forecast["effect"])
            if play >= boundary:
                label((805, 252), "Observed", 25)
                grid(draw, 805, 291, actual, forecast["effect"])
                label((550, 471), "All 25 squares matched.", 25, TEAL)
            if complete:
                label((550, 531), "Final game counter", 20, MUTED)
                canvas.paste(
                    outcome.resize((375, 59), Image.Resampling.NEAREST), (550, 560)
                )
            elif boundary <= time < boundary + pause:
                label((550, 535), "Replay paused at the next input.", 20, MUTED)
            elif play < seconds(forecast["made_ns"]):
                label((550, 472), "Watching the opening moves…", 20, MUTED)
            encoder.stdin.write(canvas.tobytes())
        encoder.stdin.close()
        if encoder.wait():
            raise RuntimeError("FFmpeg could not encode the replay")
    return dict(
        frames=frames,
        fps=FPS,
        seconds=frames / FPS,
        example_click=picked + 1,
        changed=forecast["effect"].bit_count(),
        expected=forecast["expected"],
        observed=actual,
        click_frame=clicks[picked]["frame"],
        observed_frame=next_move["frame"],
        source_frame_times=times,
        comparison_display_time=boundary,
        pause_seconds=pause,
        end_time=finish + pause,
    )


if __name__ == "__main__":
    print(json.dumps(render(Path(sys.argv[1])), indent=2))
