"""Measure the instruction reader and visible player on identical, previously graded inputs."""
from argparse import ArgumentParser
from pathlib import Path
from runpy import run_path
import json
import sys


HERE = Path(__file__).resolve().parent
config = run_path(str(HERE / "prepare.py"))
digest, read = config["digest"], config["read"]
PRACTICE = {
    "known": "88615f6d6ca5612f7ecd2b9eebb26f03d41f9a8885adb451630aaeb68d0b9442",
    "prior": "ce0acd5f7aa00094bf3dc1f942f9e3b91b64227b5be0413ba3eed40146842ce9",
    "repeat": "6f721fd0d3c00996cd22c40a926b1223bdc504b00066906c7c6e61c68b322d5a",
    "fresh": config["LAST_TEST"],
}
SENTENCES = "4be6d92a1759187cc8b1195bfd12dcbbf776d1014f1cac899b8c2da84e7411a9"


def language(reader):
    path = HERE / "phrasing.json"
    assert digest(path) == SENTENCES
    rows = read(path)
    assert len(rows) == 24 and all(bool(r["expected"]) == (i < 12) for i, r in enumerate(rows))
    answers = []
    for row in rows:
        result = reader.road_instructions(row["controls"], row["description"])
        answers.append(list(result) if result else None)
    return dict(source=SENTENCES, responses=answers,
                correct=sum(result == row["expected"] for result, row in zip(answers[:12], rows[:12])),
                withheld=answers[12:].count(None))


def positions(reader, folder, card, case, binding):
    assert digest(folder / "pictures.json") == card["evidence"]["pictures.json"]
    samples = read(folder / "pictures.json")
    assert len(samples) == card["steps"] == 149 and card["active"] == 0

    def decode(sample):
        path = folder / "pictures" / (sample[1] + ".jpg")
        assert digest(path) == sample[1]
        return reader.road_picture(path.read_bytes(), tuple(case["viewport"]), binding[0])

    visible = []
    for item in samples:
        recent = item["recent"]
        assert len(recent) == 4 and recent[-1][1] == item["image"]
        player = reader.RoadCrossing(*binding)
        if player.calibrate(decode(recent[0]), decode(recent[-1])):
            visible.append(item["frame"])
    return dict(turns=len(samples), identified=len(visible), first=visible[0] if visible else None)


def measure(modules, kit, benchmarks, archive, build, fourth=None):
    previous = benchmarks / "unseen-roads/repair"
    assert digest(previous / "build.json") == config["builder"]["PARENT"]
    assert digest(archive / "registration.json") == config["LAST_TEST"]
    assert digest(archive / "results.json") == "860eaf90dcf54e408b6edecc59078bc74462ffe0959163120a18482fa659ecea"
    games = read(archive / "results.json")["games"]
    manifest = read(build)
    for name, pin in manifest["files"].items():
        assert digest(modules / name) == pin
    sys.path[:0] = [str(modules), str(kit)]
    import moving_lanes as reader

    assert Path(reader.__file__).parent == modules
    cases = {}
    for group, expected in PRACTICE.items():
        path = previous / group / "registration.json"
        assert digest(path) == expected
        for name, case in read(path)["cases"].items():
            entry = case["registry"]
            binding = reader.road_instructions(entry["controls"], entry["description"])
            result = dict(binding=binding, forward=case["proof"][0][2]["key"])
            if group == "fresh" and binding:
                folder = archive / "pairs" / (name + "-trial")
                result["camera"] = positions(reader, folder, games[name]["players"]["trial"], case, binding)
            cases[entry["title"]] = result
    assert len(cases) == 13
    forward = sum(bool(row["binding"]) and row["binding"][0] == row["forward"] for row in cases.values())
    result = dict(notebook=manifest["notebook"], reader=manifest["files"]["moving_lanes.py"],
                  development=language(reader), cases=cases, forward=forward)
    if fourth:
        assert digest(fourth) == config["FOURTH_TEST"]
        result["fourth"] = {}
        for case in read(fourth)["cases"].values():
            brief = case["registry"]
            binding = reader.road_instructions(brief["controls"], brief["description"])
            result["fourth"][brief["title"]] = dict(binding=binding, forward=case["proof"][0][2]["key"])
    return result


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for item in ("modules", "kit", "benchmarks", "archive", "build"):
        cli.add_argument(item, type=lambda path: Path(path).resolve())
    cli.add_argument("--fourth", type=Path, help="Also evaluate the fourth frozen set after play")
    args = cli.parse_args()
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Use python -I -B with assertions enabled")
    print(json.dumps(measure(**vars(args)), indent=2, allow_nan=False))
