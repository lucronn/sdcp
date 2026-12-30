"""Find the first disagreement between the two live runs and inspect that shared JPEG."""
from argparse import ArgumentParser
from io import BytesIO
import json
from pathlib import Path
from runpy import run_path
import sys
from tempfile import TemporaryDirectory

from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from responses import camera


def recording(archive, folder, build, destination):
    from panel import digest, read

    source = folder / "recordings/forfour"
    report = read(folder / "compare.json")
    row = report["games"]["forfour"]
    assert report["build"] == digest(build / "build.json")
    assert row["capture"] == digest(source / "capture.json")
    capture = read(source / "capture.json")
    assert capture["card"]["scores"] == row["scores"]
    assert report["notebook"] == capture["player"]["notebook"] == digest(build / "sdcp-contest.ipynb")
    for name, pin in capture["player"]["modules"].items():
        assert digest(build / "modules" / name) == pin
    path = source / "pictures.tar.xz"
    assert digest(path) == capture["archive"]["sha256"]
    assert archive.restore(path, ["turn"], destination) == capture["archive"]["pictures"]
    frames, delivered = camera(destination / "turn", capture["card"])
    assert len(frames) == 1196
    return frames, delivered, row


def contrast(picture, point):
    """Compare a hole with the rim of the ring at the learned pivot."""
    with Image.open(BytesIO(picture)) as image:
        rgb = image.convert("RGB")
    x, y = point
    radius = round(min(rgb.size) / 50)
    middle = rgb.getpixel(point)
    rim = [rgb.getpixel((x + dx, y + dy)) for dx, dy in
           ((radius, 0), (-radius, 0), (0, radius), (0, -radius))]
    before = min(middle) - max(min(pixel) for pixel in rim)
    after = [v - max(band) for v, band in zip(middle, zip(*rim), strict=True)]
    return dict(center=middle, rim=rim, original=before, channels=after)


def explain(args):
    sys.path[:0] = [str(args.benchmarks / "round-entry/one-key"), str(args.current / "modules"), str(args.kit)]
    from evidence import Recordings
    from panel import digest, read

    old = read(args.pilot / "build.json")["files"]
    new = read(args.current / "build.json")["files"]
    assert old.keys() == new.keys() and [k for k in old if old[k] != new[k]] == ["agent.py"]
    archive = Recordings(args.benchmarks)
    with TemporaryDirectory() as dest:
        first = Path(dest) / "first"
        left, earlier, pilot = recording(archive, HERE / "pilot", args.pilot, first)
        right, later, fixed = recording(archive, HERE, args.current, Path(dest) / "second")
        apply = min(set(earlier).symmetric_difference(later))
        assert apply in earlier and left[:apply] == right[:apply]
        split = next(i for i, (a, b) in enumerate(zip(left, right, strict=True), 1) if a != b)
        assert split > apply

        def image(frame):
            assert 1 <= frame <= apply
            path = first / "turn/pictures" / (left[frame - 1] + ".jpg")
            assert digest(path) == path.stem
            return path.read_bytes()

        seen = pilot["study"]["transitions"][0]
        assert seen == fixed["study"]["transitions"][0]
        frame = apply - 4
        picture = image(frame)
        results = {}
        for label, build in (("pilot", args.pilot), ("current", args.current)):
            player = run_path(str(build / "modules/agent.py"))
            board = player["RingBoard"]
            start = board.read(image(seen["delivered"]))
            end = board.read(image(seen["observed"]), start.incoming)
            turn = player["BoardTurn"].learn(start, end)
            assert list(turn.center) == seen["center"] and turn.direction == seen["direction"]
            scene = board.read(picture)
            results[label] = dict(pieces=len(scene.pieces) if scene else None, steps=turn.choose(scene))
        assert results["pilot"]["pieces"] is None and results["current"]["steps"] == 0
        evidence = contrast(picture, seen["center"])
        assert evidence["original"] <= 42 < max(evidence["channels"])
        return dict(frame=frame, jpeg=left[frame - 1], delivered=apply, first_changed_picture=split,
                    pivot=seen["center"], threshold=42, contrast=evidence, readings=results,
                    confirmed_taps=dict(pilot=len(earlier), current=len(later)),
                    scores={name: {t: result["points"] for t, result in row["scores"].items()}
                            for name, row in (("pilot", pilot), ("current", fixed))})


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    for path in ("benchmarks", "kit", "pilot", "current"):
        parser.add_argument(path, type=lambda p: Path(p).resolve())
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        parser.error("Use python -I -B with assertions enabled")
    print(json.dumps(explain(parser.parse_args()), indent=2, allow_nan=False))
