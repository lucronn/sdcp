"""Check where the frozen player accepted a crossing from the supplied instructions."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import sys


def inspect_curb(lanes, folder, case, card, binding):
    index = (folder / "pictures.json").read_bytes()
    assert sha256(index).hexdigest() == card["evidence"]["pictures.json"]
    requests = json.loads(index)
    assert len(requests) == card["steps"] == 149 and card["active"] == 0
    key, color = binding

    def picture(sample):
        image = (folder / "pictures" / (sample[1] + ".jpg")).read_bytes()
        assert sha256(image).hexdigest() == sample[1]
        return lanes.road_picture(image, tuple(case["viewport"]), key)

    opening = None
    layouts = 0
    identified = 0
    for request in requests:
        before = picture(request["recent"][0])
        now = picture(request["recent"][-1])
        layout = lanes.road_centers(before, now)
        if layout is None:
            continue
        layouts += 1
        centers, pitch = layout
        pieces = lanes.road_pieces(now, centers[0], pitch, color)
        identified += len(pieces) == 1
        if request["frame"] == 4:
            top = max(0, round(centers[0] - .41 * pitch))
            bottom = round(centers[0] + .41 * pitch) + 1
            mask = lanes.road_marker(now[top:bottom], color)
            opening = dict(frame=4, picture=request["image"], pitch=pitch,
                           tested=int(mask.size), matching=int(mask.sum()), pieces=len(pieces))
    assert opening is not None
    return dict(requests=len(requests), layouts=layouts, unique_marker=identified, opening=opening)


def inspect(modules, kit, records, fresh):
    manifest = json.loads((records / "build.json").read_bytes())
    source = (modules / "moving_lanes.py").read_bytes()
    reader = sha256(source).hexdigest()
    assert reader == manifest["files"]["moving_lanes.py"]
    sys.path[:0] = [str(modules), str(kit)]
    import moving_lanes as lanes

    assert Path(lanes.__file__).resolve() == modules / "moving_lanes.py"
    report = {}
    for group in ("known", "prior", "repeat", "fresh"):
        path = records / group / "registration.json"
        plan = json.loads(path.read_bytes())
        assert plan["books"]["trial"] == manifest["notebook"]
        assert plan["agents"]["trial"]["moving_lanes.py"] == reader
        games = {}
        for name, case in plan["cases"].items():
            brief = case["registry"]
            controls, goal = brief["controls"], brief["description"]
            words = " ".join((controls + ". " + goal).lower().replace("’", "'").split())
            games[name] = dict(title=brief["title"], hazard=bool(lanes._road_hazards(words)),
                               color=lanes._road_marker(words), key=lanes._road_key(words),
                               binding=lanes.road_instructions(controls, goal))
        if group == "fresh":
            results = json.loads((records / group / "results.json").read_bytes())
            assert results["registration"] == sha256(path.read_bytes()).hexdigest()
            for name, game in games.items():
                card = results["games"][name]["players"]["trial"]
                if game["binding"] and card["active"] == 0:
                    folder = fresh / "pairs" / (name + "-trial")
                    game["curb"] = inspect_curb(lanes, folder, plan["cases"][name], card, game["binding"])
        report[group] = dict(registration=sha256(path.read_bytes()).hexdigest(), games=games)
    return dict(reader=reader, groups=report)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for item in ("modules", "kit", "records", "fresh"):
        cli.add_argument(item, type=lambda value: Path(value).resolve())
    args = cli.parse_args()
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Use python -I -B with assertions enabled")
    print(json.dumps(inspect(**vars(args)), indent=2, allow_nan=False))
