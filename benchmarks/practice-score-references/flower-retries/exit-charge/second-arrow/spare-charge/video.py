"""Check the full game clocks and compare original gateway photos with both films and the comparison."""

from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import subprocess
import tarfile

from PIL import Image, ImageChops, ImageStat

HERE = Path(__file__).resolve().parent
SECOND = HERE / "supply-shortage"


def geometry(movie):
    result = subprocess.check_output(
        [
            "ffprobe",
            "-v",
            "error",
            "-select_streams",
            "v:0",
            "-show_entries",
            "stream=width,height,nb_frames,avg_frame_rate",
            "-of",
            "json",
            str(movie),
        ]
    )
    (stream,) = json.loads(result)["streams"]
    return (
        stream["width"],
        stream["height"],
        int(stream["nb_frames"]),
        stream["avg_frame_rate"],
    )


def screenshot(movie, seconds, size):
    raw = subprocess.check_output(
        [
            "ffmpeg",
            "-v",
            "error",
            "-threads",
            "1",
            "-ss",
            str(seconds),
            "-i",
            str(movie),
            "-frames:v",
            "1",
            "-threads",
            "1",
            "-filter_threads",
            "1",
            "-f",
            "rawvideo",
            "-pix_fmt",
            "rgb24",
            "-",
        ]
    )
    return Image.frombytes("RGB", size, raw)


def check_pixels(expected, actual):
    errors = ImageStat.Stat(ImageChops.difference(expected, actual)).mean
    assert max(errors) < 8, errors


def original(photos, digest):
    jpeg = photos.extractfile(digest + ".jpg").read()
    assert sha256(jpeg).hexdigest() == digest
    with Image.open(BytesIO(jpeg)) as source:
        return source.convert("RGB")


def verify_camera(path, frames, archive, samples):
    movie = path.with_suffix(".mp4")
    assert geometry(movie) == (960, 600, frames, "5/1")
    times = list(map(json.loads, path.with_suffix(".jsonl").read_text().splitlines()))
    assert times == [[4 * i, i / 5] for i in range(1, frames + 1)]
    with tarfile.open(archive) as photos:
        for frame, digest in samples:
            img = original(photos, digest).resize((960, 600), Image.Resampling.BICUBIC)
            check_pixels(img, screenshot(movie, (frame // 4 - 1) / 5, img.size))


def verify_score_frame(movie, peak, jpeg):
    assert sha256(jpeg).hexdigest() == peak["sha256"]
    with Image.open(BytesIO(jpeg)) as im:
        expected = im.convert("RGB").resize((960, 600), Image.Resampling.BICUBIC)
    check_pixels(
        expected,
        screenshot(
            movie,
            (peak["frame"] // 4 - 1) / 5,
            expected.size,
        ),
    )


def verify_peak():
    peak = json.loads((SECOND / "december-score.json").read_bytes())["photograph"]
    verify_score_frame(
        SECOND / "full-december-supply-rule.mp4",
        peak,
        (SECOND / "december-peak.jpg").read_bytes(),
    )


def verify_partials():
    partial = HERE / "repeat-with-one-missed-picture"
    times = list(
        map(json.loads, partial.with_suffix(".jsonl").read_text().splitlines())
    )
    assert geometry(partial.with_suffix(".mp4")) == (960, 600, 943, "5/1")
    assert times == [[f, f / 20] for f in range(4, 3777, 4) if f != 144]
    grid = json.loads((HERE / "incomplete-repeat-grid.json").read_bytes())
    assert grid["observed_points"] == 943 and grid["missed_points"] == dict(
        already_rendered=0, wall_clock_only=1, unresolved=0
    )
    with (
        tarfile.open(HERE / "incomplete-turns.tar.xz") as logs,
        tarfile.open(HERE / "incomplete-repeat-pictures.tar.xz") as photos,
    ):
        turns = {
            r["frame"]: r for r in map(json.loads, logs.extractfile("repeat.jsonl"))
        }
        for frame in (2920, 3656):
            img = original(photos, turns[frame]["image_sha256"]).resize(
                (960, 600), Image.Resampling.BICUBIC
            )
            check_pixels(
                img,
                screenshot(
                    partial.with_suffix(".mp4"),
                    times.index([frame, frame / 20]) / 5,
                    img.size,
                ),
            )
    extra = json.loads((HERE / "unfinished-recordings.json").read_bytes())
    with tarfile.open(HERE / "incomplete-turns.tar.xz") as logs:
        for record in extra:
            path = HERE / "unfinished-cameras" / record["stem"]
            rows = list(map(json.loads, logs.extractfile(record["log"] + ".jsonl")))
            times = list(
                map(json.loads, path.with_suffix(".jsonl").read_text().splitlines())
            )
            assert times == [[row["frame"], row["seconds"]] for row in rows]
            assert len(times) == record["steps"] and geometry(
                path.with_suffix(".mp4")
            ) == (960, 600, len(times), "5/1")
            frame = record["sample_frame"]
            pos = times.index([frame, frame / 20])
            jpeg = path.with_suffix(".jpg").read_bytes()
            assert (
                sha256(jpeg).hexdigest()
                == record["sample_sha256"]
                == rows[pos]["image_sha256"]
            )
            with Image.open(BytesIO(jpeg)) as im:
                expected = im.convert("RGB").resize(
                    (960, 600), Image.Resampling.BICUBIC
                )
            check_pixels(
                expected, screenshot(path.with_suffix(".mp4"), pos / 5, expected.size)
            )
    return extra


def verify_score_clip():
    movie = HERE / "the-last-few-moves.mp4"
    assert geometry(movie) == (1280, 720, 160, "10/1")
    with Image.open(HERE / "two-entrances.jpg") as entrances:
        check_pixels(entrances.convert("RGB"), screenshot(movie, 1, (1280, 720)))
    for game_frame, film_second in ((7536, 7), (7592, 9.8), (7644, 14)):
        full = screenshot(
            SECOND / "full-december-supply-rule.mp4",
            (game_frame // 4 - 1) / 5,
            (960, 600),
        )
        original_panel = full.resize((704, 440), Image.Resampling.LANCZOS)
        picture = screenshot(movie, film_second, (1280, 720))
        check_pixels(
            original_panel.crop((4, 4, 700, 436)), picture.crop((44, 179, 740, 611))
        )


def verify_available():
    """Verify the published footage directly from the archived gateway replies."""
    from rebuild_repeat import compare

    assert compare() == json.loads((SECOND / "repeat-check.json").read_bytes())
    timing = json.loads((HERE / "route-delays.json").read_bytes())["shortage-september"]
    peak = timing["complete_peak"]
    assert peak == timing["late_peak"] and timing["missing_through_late_peak"] == 0
    verify_camera(
        SECOND / "full-september-supply-rule",
        timing["scheduled"],
        HERE / "excluded-repeat-receipts.tar.xz",
        [(peak["frame"], peak["picture"])],
    )
    with tarfile.open(SECOND / "repeat.tar.xz") as repeat:
        rows = list(map(json.loads, repeat.extractfile("turns.jsonl")))
        verify_camera(
            SECOND / "supply-rule-repeat",
            1949,
            SECOND / "originals.tar.xz",
            [(f, rows[f // 4 - 1]["image_sha256"]) for f in (3656, 3664)],
        )
    with (
        tarfile.open(HERE / "fork-control.tar.xz") as control,
        tarfile.open(HERE / "repeat.tar.xz") as repeat,
    ):
        for stem, archive, frames, picture_folder, wanted in [
            (
                "december-control-opening",
                control,
                764,
                HERE / "junction-pictures.tar.xz",
                (2920, 2928),
            ),
            (
                "left-turn-repeat",
                repeat,
                944,
                SECOND / "originals.tar.xz",
                (3656, 3664),
            ),
        ]:
            rows = list(map(json.loads, archive.extractfile("turns.jsonl")))
            assert [r["frame"] for r in rows] == list(range(4, 4 * frames + 1, 4))
            verify_camera(
                HERE / stem,
                frames,
                picture_folder,
                [(f, rows[f // 4 - 1]["image_sha256"]) for f in wanted],
            )
    # The complete December game is an overlay. Its original score photo is independently verified below.
    for source in (
        SECOND / "full-december-supply-rule",
        HERE / "full-december-left-turn",
    ):
        assert geometry(source.with_suffix(".mp4")) == (960, 600, 2999, "5/1")
        assert list(
            map(json.loads, source.with_suffix(".jsonl").read_text().splitlines())
        ) == [[i * 4, i / 5] for i in range(1, 3000)]
    first = json.loads((HERE / "fresh-boards.json").read_bytes())["games"][
        "december-first"
    ]["peak"]
    verify_score_frame(
        HERE / "full-december-left-turn.mp4",
        first,
        (HERE / "december-left-peak.jpg").read_bytes(),
    )
    verify_peak()
    verify_score_clip()
    extra = verify_partials()
    print(
        "Verified the 16-second comparison, six complete recordings and",
        1 + len(extra),
        "recordings from excluded runs",
    )


def verify():
    first = json.loads((HERE / "results.json").read_bytes())
    second = json.loads((SECOND / "results.json").read_bytes())
    junction = first["fork"]["pictures"][1:5]
    later = [
        (r["shortage_trial"]["frame"], r["shortage_trial"]["picture"])
        for r in second["fork"]["photos"]
    ]
    september = second["entries"]["september"]
    cases = [
        (
            HERE / "full-december-left-turn",
            2999,
            HERE / "junction-pictures.tar.xz",
            [(p["frame"], p["trial"]["picture"]) for p in junction],
        ),
        (
            SECOND / "full-december-supply-rule",
            2999,
            SECOND / "originals.tar.xz",
            later,
        ),
        (
            HERE / "december-control-opening",
            764,
            HERE / "junction-pictures.tar.xz",
            [(p["frame"], p["parent"]["picture"]) for p in junction],
        ),
        (
            HERE / "left-turn-repeat",
            944,
            SECOND / "originals.tar.xz",
            [
                (r["left_trial"]["frame"], r["left_trial"]["picture"])
                for r in second["fork"]["photos"]
            ],
        ),
        (
            SECOND / "full-september-supply-rule",
            2999,
            SECOND / "originals.tar.xz",
            [(september["frame"], september["picture"])],
        ),
        (SECOND / "supply-rule-repeat", 1949, SECOND / "originals.tar.xz", later),
    ]
    for case in cases:
        verify_camera(*case)
    verify_peak()
    verify_score_clip()
    extra = verify_partials()
    film = HERE / "eight-charge.mp4"
    assert geometry(film) == (1280, 720, 270, "10/1")
    with Image.open(HERE / "two-entrances.jpg") as entrances:
        check_pixels(entrances.convert("RGB"), screenshot(film, 0, (1280, 720)))
    pair = screenshot(film, 10, (1280, 720))
    with tarfile.open(SECOND / "originals.tar.xz") as photos:
        for x, role in [(40, "left_trial"), (660, "shortage_trial")]:
            img = original(photos, second["fork"]["photos"][1][role]["picture"])
            w, h = img.size
            step = min(w / 30, h / 22)
            left, top = (w - 30 * step) / 2, (h - 20 * step) / 2
            crop = tuple(
                round(v)
                for v in (
                    left + 7.5 * step,
                    top + 7.5 * step,
                    left + 17.5 * step,
                    top + 13.5 * step,
                )
            )
            expected = img.crop(crop).resize((580, 348), Image.Resampling.LANCZOS)
            check_pixels(
                expected.crop((4, 4, 576, 344)), pair.crop((x + 4, 221, x + 576, 561))
            )
    print(
        "Verified",
        943 + sum(r[1] for r in cases) + sum(r["steps"] for r in extra),
        "camera timestamps,",
        3 + len(extra) + sum(len(r[3]) for r in cases),
        "original photos and both 720p comparison panels.",
    )


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--available",
        action="store_true",
        help="Verify the recordings published ahead of qualification.",
    )
    args = parser.parse_args()
    if args.available:
        verify_available()
    else:
        verify()
