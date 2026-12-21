"""Check both panes of the replay against the original gateway pictures."""

from argparse import ArgumentParser
from bisect import bisect_right
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from subprocess import check_output

from PIL import Image, ImageChops, ImageStat

STUDY = Path(__file__).resolve().parent


def verify(study, roots):
    manifest = json.loads((study / "film-frames.json").read_bytes())
    video = study / "two-linux-boards.mp4"
    assert sha256(video.read_bytes()).hexdigest() == manifest["mp4"]
    views = manifest["source_frames"]
    probe = json.loads(
        check_output(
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
                video,
            ]
        )
    )["streams"][0]
    assert (probe["width"], probe["height"], probe["r_frame_rate"]) == (
        816,
        680,
        "10/1",
    )
    assert int(probe["nb_frames"]) == len(views)
    schedule = [*range(1, manifest["last_tick"], 32), *([manifest["last_tick"]] * 20)]
    assert len(schedule) == len(views)
    assert (
        manifest["cases"] == ["comparison", "fresh"]
        and manifest["fps"] == 10
        and manifest["speed"] == 16
    )
    for side, root in enumerate(roots):
        frames = {}
        for packet in json.loads((root / "game/pictures.json").read_bytes()):
            for seconds, key in [
                *packet["recent"],
                (packet["seconds"], packet["image"]),
            ]:
                index = round(seconds * 20)
                assert frames.setdefault(index, key) == key
        ticks = sorted(frames)
        for requested, row in zip(schedule, views, strict=True):
            selected = ticks[max(0, bisect_right(ticks, requested) - 1)]
            assert row[side] == [selected, frames[selected]]
    samples = sorted({round(k * (len(views) - 1) / 8) for k in range(9)})
    maximum = 0.0
    for i in samples:
        png = check_output(
            [
                "ffmpeg",
                "-v",
                "error",
                "-ss",
                f"{i / 10:.1f}",
                "-i",
                video,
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
            for x, root, (_, key) in zip([23, 418], roots, views[i], strict=True):
                raw = (root / "game/pictures" / (key + ".jpg")).read_bytes()
                assert sha256(raw).hexdigest() == key
                with Image.open(BytesIO(raw)) as original:
                    expected = (
                        original.convert("RGB")
                        .crop((143, 69, 698, 796))
                        .resize((375, 491), Image.Resampling.LANCZOS)
                    )
                panel = decoded.convert("RGB").crop((x, 118, x + 375, 118 + 491))
                rms = max(ImageStat.Stat(ImageChops.difference(panel, expected)).rms)
                maximum = max(maximum, rms)
                if rms > 9:
                    raise ValueError(
                        f"Replay frame {i} panel at {x} differs from its original JPEG (RMS {rms:.2f})"
                    )
    return dict(
        mp4=manifest["mp4"],
        encoded_frames=len(views),
        duration_s=len(views) / 10,
        camera_references_checked=2 * len(views),
        decoded_panels_checked=len(samples) * 2,
        sampled_frames=samples,
        maximum_channel_rms=round(maximum, 3),
    )


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("comparison", type=Path)
    cli.add_argument("fresh", type=Path)
    args = cli.parse_args()
    print(json.dumps(verify(STUDY, [args.comparison, args.fresh]), indent=2))
