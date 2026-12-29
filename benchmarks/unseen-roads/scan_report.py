"""Compare lane estimates on matched public SDK pictures from the Dune rematch."""
from argparse import ArgumentParser
from dataclasses import asdict
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from runpy import run_path
import sys
import tarfile
from types import SimpleNamespace


EARLIER = "fa20e387955cfad7b0968a88fe1386319816c43fbccb7a293c07f17fdf01259d"
REVISED = "0ae3acd2276803cbd830bd29bd5aad3a50e26875fe46eb5d672f1fc3550785f4"
RESULTS = "659c012ac09a895f150c9fd2341bc27ec4434220a3f401cae9d76a5e3e33bb42"
ARCHIVE = "2df7805db38ba9ed1648e4dd4ede506214be957f43de3adfb2dab377775516ed"


def checked(path, expected):
    data = path.read_bytes()
    assert sha256(data).hexdigest() == expected, path.name
    return data


def pictures(folder, card):
    data = checked(folder / "cameras/dune.tar.xz", ARCHIVE)
    images = {}
    with tarfile.open(fileobj=BytesIO(data), mode="r|xz") as archive:
        for member in archive:
            path = Path(member.name)
            if path == Path("pairs/dune-trial/pictures.json"):
                index = archive.extractfile(member).read()
                assert sha256(index).hexdigest() == card["evidence"]["pictures.json"]
                requests = json.loads(index)
            elif path.parent == Path("pairs/dune-trial/pictures") and path.suffix == ".jpg":
                jpeg = archive.extractfile(member).read()
                assert sha256(jpeg).hexdigest() == path.stem and path.stem not in images
                images[path.stem] = jpeg
    assert len(requests) == card["steps"] == 149
    assert len(images) == card["distinct"] == card["pictures"] == 596
    assert {key for row in requests for _, key in row["recent"]} == images.keys()
    return requests, images


def counts(pairs):
    n = len(pairs)
    earlier = sum(old is not None for old, new in pairs)
    revised = sum(new is not None for old, new in pairs)
    return dict(samples=n, earlier_supported=earlier, earlier_missing=n - earlier,
                revised_supported=revised, revised_missing=n - revised,
                added=sum(old is None and new is not None for old, new in pairs),
                disagreements=sum(old is not None and old != new for old, new in pairs))


def compare(benchmarks, earlier_modules, revised_modules, kit):
    folder = benchmarks / "road-crossing/followup"
    first = json.loads(checked(folder / "build.json", EARLIER))
    second = json.loads(checked(revised_modules.parent / "build.json", REVISED))
    card = json.loads(checked(folder / "results.json", RESULTS))["games"]["dune"]["players"]["trial"]
    assert card["notebook"] == first["notebook"] == second["parent"]
    assert [k for k, v in first["files"].items() if second["files"][k] != v] == ["moving_lanes.py"]
    for modules, build in ((earlier_modules, first), (revised_modules, second)):
        for name in ("moving_lanes.py", "change_scan.py", "jpeg_rows.py"):
            checked(modules / name, build["files"][name])
    sys.path[:0] = [str(earlier_modules), str(kit)]
    readers = [SimpleNamespace(**run_path(str(root / "moving_lanes.py")))
               for root in (earlier_modules, revised_modules)]
    requests, images = pictures(folder, card)
    info = requests[0]["info"]
    grid, fps = info["grid_frames"], info["fps"]
    interval, step, tick = (grid - 1) / fps, grid / fps, 1 / fps
    # road_window checks one immediate landing through the next possible departure.
    finish = 3 * step + tick
    size = info["width"], info["height"]
    bindings = [r.road_instructions(info["controls"], info["description"]) for r in readers]
    assert bindings[0] == bindings[1]
    key, color = bindings[0]
    player = readers[0].RoadCrossing(key, color)
    examples = []
    for turn, request in enumerate(requests, 1):
        frame, recent = request["frame"], request["recent"]
        assert frame == turn * grid and len(recent) == grid
        assert recent[-1] == [request["seconds"], request["image"]]
        assert all(t == (frame - grid + i) / fps for i, (t, _) in enumerate(recent, 1))
        pair = [readers[0].road_picture(images[recent[i][1]], size, key) for i in (0, -1)]
        if turn == 1:
            assert player.calibrate(*pair)
            centers = player.centers[1:-1]
            lanes = [[] for _ in centers]
        for lane, center in enumerate(centers, 1):
            old, new = [r.traffic_lane(*pair, center, player.pitch, interval) for r in readers]
            values = (asdict(old) if old else None, asdict(new) if new else None)
            lanes[lane - 1].append(values)
            if lane == 2 and frame in (200, 204, 208, 448, 452, 456):
                assert old is None and new is not None
                _, go = readers[1].road_window([new], player.x, player.radius, step, tick, 0)
                examples.append(dict(frame=frame, earlier=values[0], revised=values[1],
                                     clearance_px=new.clearance(player.x, step, finish),
                                     immediate_single_lane=go))
    total = counts([pair for lane in lanes for pair in lane])
    assert total["disagreements"] == 0 and len(examples) == 6
    return dict(archive=ARCHIVE, pictures_index=card["evidence"]["pictures.json"],
                requests=len(requests), pictures=len(images), grid_frames=grid, fps=fps,
                earlier=first["files"]["moving_lanes.py"], revised=second["files"]["moving_lanes.py"],
                total=total, lanes=[dict(lane=i, **counts(rows)) for i, rows in enumerate(lanes, 1)],
                single_lane=dict(calibration_frame=requests[0]["frame"], x_px=player.x,
                                 radius_px=player.radius, required_px=player.radius + 1 + finish / (step - tick)),
                lane_2_examples=examples)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for field in ("benchmarks", "earlier_modules", "revised_modules", "kit"):
        cli.add_argument(field, type=lambda arg: Path(arg).resolve())
    args = cli.parse_args()
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Use python -I -B with assertions enabled")
    print(json.dumps(compare(**vars(args)), indent=2, allow_nan=False))
