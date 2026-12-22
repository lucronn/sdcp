"""Reconstruct the first changed key from the shared picture and preceding observed height."""

from argparse import ArgumentParser
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
import json
import sys

from measure import read, differences

HERE = Path(__file__).resolve().parent


def flight_module(folder, label):
    spec = spec_from_file_location("flight_" + label, folder / "thrust_flight.py")
    module = module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def targets(games, released, trial):
    sys.path.insert(0, str(released))
    from agent import game_thumbnail, component_boxes

    old, new = (games / ("B-" + k) for k in ("released", "trial"))
    diff = differences(old, new)
    if diff is None:
        return None
    assert diff["same_picture"]
    packets = {p["frame"]: p for p in read(old / "pictures.json")}
    frame = diff["frame"]
    drivers = (flight_module(released, "released"), flight_module(trial, "trial"))
    from types import SimpleNamespace

    images, views = [], []
    for tick in (frame - 4, frame):
        packet = packets[tick]
        image = game_thumbnail(
            (old / "pictures" / (packet["image"] + ".jpg")).read_bytes(), 320
        )
        previous_x = (views[0].craft[0] + views[0].craft[2]) / 2 if views else None
        view = drivers[0].flight_view(image, component_boxes, previous_x)
        assert view
        images.append(image)
        views.append(view)
    assert len(views[1].openings) == 1
    replies, heights = [], []
    key = drivers[0].thrust_key(
        packets[4]["info"]["controls"].lower(),
        packets[4]["info"]["description"].lower(),
    )
    for driver in drivers:
        pilot = driver.ThrustFlight(key)
        for tick, image in zip((frame - 4, frame), images, strict=True):
            obs = SimpleNamespace(elapsed_s=tick / 20, held=packets[tick]["held"])
            reply = pilot.decide(image, obs, component_boxes)
        replies.append([reply[0], reply[1]])
        heights.append(driver.aim_height(views[1]))
    assert replies == [diff["previous"], diff["revised"]]
    return dict(
        frame=frame,
        seconds=frame / 20,
        picture=packets[frame]["image"],
        previous_picture=packets[frame - 4]["image"],
        analysis_size=list(images[1].size),
        field_center=views[1].center_y,
        gate=list(views[1].openings[0]),
        craft=list(views[1].craft),
        released_target=heights[0],
        trial_target=heights[1],
        replies=replies,
    )


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for k in ("games", "released", "trial"):
        cli.add_argument(k, type=lambda value: Path(value).resolve())
    cli.add_argument("--write", action="store_true")
    a = cli.parse_args()
    measured = targets(a.games, a.released, a.trial)
    path = HERE / "targets.json"
    if a.write:
        path.write_text(json.dumps(measured, indent=2) + "\n")
    else:
        assert measured == read(path)
    print(json.dumps(measured))
