"""Show both actual players on a shared game clock for each recorded course."""

from argparse import ArgumentParser
from bisect import bisect_right
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import tarfile
from tempfile import TemporaryDirectory

from PIL import Image, ImageDraw, ImageFont
from replay_notebook import lines, RACING

sys.path.insert(0, str(RACING / "paired-arrows"))
from motion import field_bounds

PANE = 338
LEFT = (20, 382)
TOP = 91
WIDTH, HEIGHT = 740, 496
FPS, SPEED = 10, 4


def files(root, course, role):
    folder = root / f"{course}-{role}"
    packets = list(lines(folder / "packets.jsonl"))
    turns = list(lines(folder / "turns.jsonl"))
    photos, actions = {}, {}
    for p, t in zip(packets, turns, strict=True):
        assert p["frame"] == t["frame"] and p["image"] == t["image_sha256"]
        for seconds, key in [
            *p["frames"],
            *p.get("history", ()),
            (p["elapsed_s"], p["image"]),
        ]:
            tick = round(seconds * 20)
            assert abs(tick / 20 - seconds) < 1e-8
            assert photos.setdefault(tick, key) == key
        actions[t["frame"]] = (t["tool"], t["params"])
    key = photos[min(photos)]
    return photos, actions, field_bounds(root / "pictures" / (key + ".jpg"))


def matching(left, right):
    common = sorted(left.keys() & right.keys())
    differences = [f for f in common if left[f] != right[f]]
    return dict(
        common=len(common),
        same=len(common) - len(differences),
        only_left=sorted(left.keys() - right.keys()),
        only_right=sorted(right.keys() - left.keys()),
        first_difference=differences[0] if differences else None,
    )


def make(root, results, fonts, folder):
    title, label, body = [
        ImageFont.truetype(str(fonts / file), size)
        for file, size in [
            ("dm-sans-bold.ttf", 28),
            ("dm-sans-bold.ttf", 18),
            ("dm-sans.ttf", 17),
        ]
    ]
    movie = folder / "two-fresh-courses.mp4"
    frames = []
    pairs = {}
    with subprocess.Popen(
        [
            "ffmpeg",
            "-v",
            "error",
            "-y",
            "-f",
            "rawvideo",
            "-pixel_format",
            "rgb24",
            "-video_size",
            f"{2 * WIDTH}x{2 * HEIGHT}",
            "-framerate",
            str(FPS),
            "-i",
            "-",
            "-an",
            "-c:v",
            "libx264",
            "-threads",
            "2",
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
    ) as process:
        for course in ("A", "B"):
            (left, la, cl), (right, ra, cr) = [
                files(root, course, role) for role in ("parent", "candidate")
            ]
            assert (
                results["courses"][course]["parent"]["seed"]
                == results["courses"][course]["candidate"]["seed"]
            )
            pair = pairs[course] = dict(
                pictures=matching(left, right),
                actions=matching(la, ra),
                bounds=[list(cl), list(cr)],
            )
            first = max(min(left), min(right))
            last = min(max(left), max(right))
            assert first < last
            sequence = [(t, False) for t in range(first, last, 20 * SPEED // FPS)] + [
                (last, True)
            ] * 12
            ticks = [sorted(left), sorted(right)]
            for when, finish in sequence:
                panel = Image.new("RGB", (WIDTH, HEIGHT), "#152027")
                draw = ImageDraw.Draw(panel)
                draw.text(
                    (20, 10),
                    f"Off Line  ·  Course {course}",
                    font=title,
                    fill="#f5f4ed",
                )
                draw.text((20, 56), "Released player", font=label, fill="#83c5f2")
                draw.text((382, 56), "Smaller car search", font=label, fill="#8ed9aa")
                source = []
                for i, (x, mapping, box) in enumerate(
                    zip(LEFT, (left, right), (cl, cr), strict=True)
                ):
                    t = ticks[i][bisect_right(ticks[i], when) - 1]
                    key = mapping[t]
                    path = root / "pictures" / (key + ".jpg")
                    assert sha256(path.read_bytes()).hexdigest() == key
                    with Image.open(path) as raw:
                        image = (
                            raw.convert("RGB")
                            .crop(box)
                            .resize((PANE, PANE), Image.Resampling.LANCZOS)
                        )
                    panel.paste(image, (x, TOP))
                    source.append([t, key])
                if finish:
                    for x, role in zip(LEFT, ("parent", "candidate"), strict=True):
                        score = results["courses"][course][role]["pictured_peak"]
                        draw.text(
                            (x, 444),
                            f"Peak  {score} points",
                            font=label,
                            fill="#f5f4ed",
                        )
                else:
                    draw.text(
                        (20, 445),
                        f"Game time  {when / 20:.1f} s",
                        font=body,
                        fill="#cad4d7",
                    )
                    draw.text((382, 445), "4× playback", font=body, fill="#cad4d7")
                # Double the pixel grid before H.264 chroma subsampling so saturated
                # one-pixel track markings survive ordinary 4:2:0 playback.
                projected = panel.resize(
                    (WIDTH * 2, HEIGHT * 2), Image.Resampling.NEAREST
                )
                process.stdin.write(projected.tobytes())
                frames.append([course, when, source])
        process.stdin.close()
        if process.wait():
            raise RuntimeError("FFmpeg could not encode both races")
    probe = json.loads(
        subprocess.check_output(
            [
                "ffprobe",
                "-v",
                "error",
                "-select_streams",
                "v:0",
                "-show_entries",
                "stream=width,height,nb_frames,r_frame_rate",
                "-of",
                "json",
                movie,
            ]
        )
    )["streams"][0]
    assert (
        probe["width"],
        probe["height"],
        probe["r_frame_rate"],
        int(probe["nb_frames"]),
    ) == (2 * WIDTH, 2 * HEIGHT, "10/1", len(frames))
    manifest = dict(
        mp4=sha256(movie.read_bytes()).hexdigest(),
        duration_s=len(frames) / FPS,
        fps=FPS,
        speed=SPEED,
        courses=pairs,
        frames=frames,
    )
    (folder / "film-frames.json").write_text(
        json.dumps(manifest, separators=(",", ":")) + "\n"
    )
    return manifest


def verify(root, folder):
    from io import BytesIO
    from PIL import ImageChops, ImageStat

    meta = json.loads((folder / "film-frames.json").read_bytes())
    movie = folder / "two-fresh-courses.mp4"
    assert sha256(movie.read_bytes()).hexdigest() == meta["mp4"]
    maximum = 0
    for i in sorted({round(v * (len(meta["frames"]) - 1) / 8) for v in range(9)}):
        course, _, views = meta["frames"][i]
        png = subprocess.check_output(
            [
                "ffmpeg",
                "-v",
                "error",
                "-ss",
                f"{i / FPS:.1f}",
                "-i",
                movie,
                "-frames:v",
                "1",
                "-c:v",
                "png",
                "-f",
                "image2pipe",
                "-",
            ]
        )
        with Image.open(BytesIO(png)) as decoded:
            for x, (_, key), box in zip(
                LEFT, views, meta["courses"][course]["bounds"], strict=True
            ):
                with Image.open(root / "pictures" / (key + ".jpg")) as raw:
                    ref = (
                        raw.convert("RGB")
                        .crop(box)
                        .resize((PANE, PANE), Image.Resampling.LANCZOS)
                    )
                pane = (
                    decoded.convert("RGB")
                    .crop((2 * x, 2 * TOP, 2 * (x + PANE), 2 * (TOP + PANE)))
                    .resize((PANE, PANE), Image.Resampling.BOX)
                )
                rms = max(ImageStat.Stat(ImageChops.difference(pane, ref)).rms)
                assert rms < 9, (i, key, rms)
                maximum = max(maximum, rms)
    return dict(
        mp4=meta["mp4"],
        seconds=meta["duration_s"],
        source_panels=2 * len(meta["frames"]),
        decoded_panels=18,
        maximum_channel_rms=round(maximum, 3),
    )


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("archive", "results", "fonts", "output"):
        cli.add_argument(name, type=Path)
    args = cli.parse_args()
    with TemporaryDirectory() as tmp:
        root = Path(tmp)
        with tarfile.open(args.archive) as source:
            source.extractall(root, filter="data")
        data = make(
            root, json.loads(args.results.read_bytes()), args.fonts, args.output
        )
        receipt = verify(root, args.output)
    (args.output / "film-check.json").write_text(json.dumps(receipt, indent=2) + "\n")
    print(json.dumps(data["courses"]))
