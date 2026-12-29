"""Compare starting curb calibration on identical, previously scored camera archives."""
from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import sys
import tarfile


PARENT = "6152dc0362ef0521a33982b9260850502f4fe656660ae1b08dd63f1ddb3c0524"
PHRASING = "4be6d92a1759187cc8b1195bfd12dcbbf776d1014f1cac899b8c2da84e7411a9"
RESULTS = {
    "unseen-roads/repair/known": "e59d412ee190026996edba210f30557fe3ea2e970eaff2bb9885cb97d96b7d36",
    "unseen-roads/repair/prior": "4ae867e076b2d32c1bf95a7643e686fd775199c66c7e13f4bf5552c4c16ccb70",
    "unseen-roads/repair/repeat": "bc493d2c852c29700ad52c7e227b8a0648dc1f7d67a80eefba25214c2d09d8ad",
    "unseen-roads/repair/fresh": "860eaf90dcf54e408b6edecc59078bc74462ffe0959163120a18482fa659ecea",
    "curb-detection/fresh": "947e35c8d1d8c6f89b52441ca0339217a47acd4fdc5449c02dc4d4d6c02b9445",
    "curb-detection/followup/fresh": "7222297a1393f877ba8e3cf9848c5e981bc9644de13d986fbe2db3e88c9020e6",
}


def checked(data, expected):
    assert sha256(data).hexdigest() == expected
    return data


def frames(path, name, pin):
    prefix = f"pairs/{name}-trial/"
    images = {}
    with tarfile.open(path, "r|xz") as archive:
        for item in archive:
            if not item.name.startswith(prefix):
                continue
            assert item.isfile()
            if item.name == prefix + "pictures.json":
                cards = json.loads(checked(archive.extractfile(item).read(), pin))
            elif item.name.endswith(".jpg"):
                key = Path(item.name).stem
                images[key] = checked(archive.extractfile(item).read(), key)
    assert len(cards) == 149
    for turn, card in enumerate(cards, 1):
        recent = card["recent"]
        assert card["frame"] == turn * 4 and len(recent) == 4 and card["image"] == recent[-1][1]
        for frame, (seconds, key) in enumerate(recent, turn * 4 - 3):
            assert seconds == frame / 20 and key in images
        yield images[recent[0][1]], images[recent[-1][1]]


def binding(reader, entry):
    answer = reader["road_instructions"](entry["controls"], entry["description"])
    return list(answer) if answer else None


def describe(reader, build, examples):
    answers = [binding(reader, entry) for entry in examples]
    correct = sum(answer == entry["expected"] for answer, entry in zip(answers[:12], examples[:12]))
    development = dict(source=PHRASING, correct=correct, withheld=answers[12:].count(None), responses=answers)
    return dict(notebook=build["notebook"], reader=build["files"]["moving_lanes.py"],
                development=development, forward=0)


def identify(reader, route, size, pair):
    if not route:
        return None
    before, now = (reader["road_picture"](image, size, route[0]) for image in pair)
    player = reader["RoadCrossing"](*route)
    if player.calibrate(before, now):
        return float(player.x)
    return None


def compare(readers, case, samples):
    routes = {role: binding(reader, case["registry"]) for role, reader in readers.items()}
    positions = {role: [] for role in readers}
    size = tuple(case["viewport"])
    for pair in samples:
        for role, reader in readers.items():
            positions[role].append(identify(reader, routes[role], size, pair))

    # A missing instruction binding gives no evidence about the camera reader.
    counts = dict.fromkeys(("same_center", "same_empty", "added", "lost", "moved", "unbound"), 0)
    if all(routes.values()):
        for before, after in zip(positions["old"], positions["new"], strict=True):
            if before == after:
                counts["same_empty" if before is None else "same_center"] += 1
            elif before is None:
                counts["added"] += 1
            elif after is None:
                counts["lost"] += 1
            else:
                counts["moved"] += 1
    else:
        counts["unbound"] = 149
    assert sum(counts.values()) == 149
    game = dict(forward=case["proof"][0][2]["key"], counts=counts)
    for role, values in positions.items():
        identified = len(values) - values.count(None) if routes[role] else None
        game[role] = dict(binding=routes[role], identified=identified, opening=values[0])
    return game


def measure(benchmarks, kit, old_modules, new_modules, new_build):
    prior = benchmarks / "curb-detection"
    old = json.loads(checked((prior / "followup/build.json").read_bytes(), PARENT))
    new = json.loads(new_build.read_bytes())
    assert new["parent"] == old["notebook"] and old["files"].keys() == new["files"].keys()
    assert [name for name, pin in old["files"].items() if new["files"][name] != pin] == ["moving_lanes.py"]
    folders = {"old": old_modules, "new": new_modules}
    builds = {"old": old, "new": new}
    for role, folder in folders.items():
        for name, pin in builds[role]["files"].items():
            checked((folder / name).read_bytes(), pin)
    # The two scripts share byte-identical dependencies.
    sys.path[:0] = [str(old_modules), str(kit)]
    readers = {role: run_path(str(folder / "moving_lanes.py")) for role, folder in folders.items()}
    examples = json.loads(checked((prior / "phrasing.json").read_bytes(), PHRASING))
    assert len(examples) == 24 and all(bool(row["expected"]) == (i < 12) for i, row in enumerate(examples))
    report = {role: describe(reader, builds[role], examples) for role, reader in readers.items()}
    games = {}
    totals = Counter()
    for study, pin in RESULTS.items():
        folder = benchmarks / study
        scores = json.loads(checked((folder / "results.json").read_bytes(), pin))
        plan = json.loads(checked((folder / "registration.json").read_bytes(), scores["registration"]))
        for name, case in plan["cases"].items():
            title = case["registry"]["title"]
            assert title not in games
            camera_pin = scores["games"][name]["players"]["trial"]["evidence"]["pictures.json"]
            samples = frames(folder / "cameras" / (name + ".tar.xz"), name, camera_pin)
            game = compare(readers, case, samples)
            games[title] = game
            totals.update(game["counts"])
            for role in readers:
                answer = game[role]["binding"]
                if answer and answer[0] == game["forward"]:
                    report[role]["forward"] += 1
    assert len(games) == 21 and sum(totals.values()) == 21 * 149
    return dict(**report, games=games, totals=dict(totals))


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for field in ("benchmarks", "kit", "old_modules", "new_modules", "new_build"):
        cli.add_argument(field, type=lambda name: Path(name).resolve())
    args = cli.parse_args()
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Use python -I -B with assertions enabled")
    print(json.dumps(measure(**vars(args)), indent=2, allow_nan=False))
