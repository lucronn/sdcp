"""Re-score saved replies against regenerated pictures. Usage: review.py REVISION FIRST"""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from random import Random
from runpy import run_path
from types import SimpleNamespace


HERE = Path(__file__).resolve().parent
FIRST = "ae41cfdc8e23443325b3ab045cbd4cbcc06b343b69b9955a0386c18b065ab620"
SECOND = "900fcfcf2cd3bf7ef4819ef4360889b948a7f13d75679f477c1b2c5ba3420642"
ORIGINAL = "unfamiliar-game-coverage/target_trials.py"
DISTRACTORS = "target-exclusions/trials.py"
SDK = {
    "protocol.py": "73cb5a7adfc55544d8d6a1e328858a3adc4719aa09b0631ee1a27f59f40d93a6",
    "inputs.py": "dbb7b98e59107dab2b88866ba908f5c2c373f569f868af665c114da1ada85db2",
    "lockstep.py": "070cd06303fc877f56c85b0a55d26cb6f3b56a390286b3a9aa216664e08640c2",
}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def pinned(path, expected):
    data = path.read_bytes()
    require(sha256(data).hexdigest() == expected, f"Changed file {path}")
    return data


def registration(folder, pin):
    draw = json.loads(pinned(folder / "draw.json", pin))
    freeze = json.loads(pinned(folder / "freeze.json", draw["freeze"]))
    return dict(**draw, **freeze["notebooks"])


def referee(path, digest):
    pinned(path, digest)
    return SimpleNamespace(**run_path(str(path)))


class Replay:
    """Supply only the logged action and elapsed time to each frozen referee."""

    def __init__(self, windows, keys, extras=()):
        self.actions = iter([row[key] for row in windows for key in keys] + list(extras))

    def send(self, request):
        self.info = request["info"]

    def poll(self, timeout):
        return True

    def recv(self):
        action = next(self.actions)
        tool, params, ns = action["tool"], action["params"], action["ns"]
        require(type(ns) is int and 0 < ns < 200_000_000, "Invalid or late decision")
        if tool == "click":
            require(set(params) <= {"x", "y", "button"} and params.get("button", "left") == "left"
                    and type(params["x"]) is int and 0 <= params["x"] < self.info["width"]
                    and type(params["y"]) is int and 0 <= params["y"] < self.info["height"],
                    "Invalid click")
        else:
            require(tool == "skip" and params == {}, "Unexpected action")
        return dict(tool=tool, params=params, ns=ns)


def report(path, notebook, seed, digest, sdk, **fields):
    data = json.loads(path.read_bytes())
    expected = dict(notebook=notebook, seed=seed, referee=digest, sdk=sdk, fps=20, delay=4,
                    python="3.14.6", pillow="12.3.0", **fields)
    for key, value in expected.items():
        require(data[key] == value, f"{path.name} changed {key}")
    return data


def compare(data, **recomputed):
    # Normalize coordinate tuples and numeric percentile keys as written by the referees.
    for name, expected in recomputed.items():
        require(data[name] == json.loads(json.dumps(expected)),
                f"Mismatch in {name} for notebook {data['notebook']} seed {data['seed']}")


def score(path, draw, notebook, judges):
    current, original, old = judges
    data = report(path, notebook, draw["seed"], draw["generator"], SDK["protocol.py"],
                  dependencies=current.SOURCES)
    channel = Replay(data["windows"], ("open", "blocked", "withheld"))
    rows = list(current.measure(channel, original, old.instructions, draw["seed"]))
    stats = current.summarize(rows)
    compare(data, windows=rows, summary=stats)
    require(stats["controls"] == 336 and stats["extra_controls"] == dict.fromkeys(current.BUSY, 42),
            "Incomplete negative controls")
    if notebook != draw["parent"]:
        require(stats["passed"] and not stats["forbidden_hits"], f"Failed thresholds in {path}")
    return stats


def regressions(folder, notebook, judges):
    current, original, old = judges
    data = report(folder / "original.json", notebook, old.SEED, current.SOURCES[ORIGINAL],
                  SDK, controls=original.CONTROLS)
    rows = [row for episode in data["episodes"] for row in episode["windows"]]
    channel = Replay(rows, ("shot", "expired"), data["exclusions"].values())
    rng = Random(old.SEED)
    episodes = [original.episode(channel, rng.getrandbits(63), size, color, old.VERBS[(i+j) % 3])
                for i, size in enumerate(original.SIZES) for j, color in enumerate(original.COLORS)]
    checks = original.exclusions(channel, rng.getrandbits(63))
    stats = original.summarize(episodes, checks)
    compare(data, episodes=episodes, exclusions=checks, summary=stats)
    require(stats["passed"] and stats["hits"] == 144 and len(checks) == 10, "Original regression")

    data = report(folder / "old168.json", notebook, 2169569175949970737, current.SOURCES[DISTRACTORS],
                  SDK, archive=None, generator=current.SOURCES[ORIGINAL])
    channel = Replay(data["windows"], ("shot", "expired"))
    rows = list(old.measure(original, channel, old.fresh(original, data["seed"])))
    distractors = old.summarize(rows, False)
    compare(data, windows=rows, summary=distractors)
    require(distractors["passed"] and distractors["hits"] >= 167, "Distractor regression")
    return dict(original=stats, exclusions=len(checks), distractors=distractors)


def review(revision, first):
    initial = registration(first, FIRST)
    final = registration(revision, SECOND)
    require(initial["parent"] == final["parent"] and initial["generator"] == final["generator"],
            "Mismatched parent or referee")
    current = referee(HERE / "trials.py", initial["generator"])
    bench = HERE.parent
    if not (bench / ORIGINAL).is_file():
        bench = HERE.parents[2] / "sdcp-progress" / "benchmarks"
    judges = (current, referee(bench / ORIGINAL, current.SOURCES[ORIGINAL]),
              referee(bench / DISTRACTORS, current.SOURCES[DISTRACTORS]))

    def pair(folder, draw):
        return dict(seed=draw["seed"], registration=draw["registration"], notebook=draw["trial"],
                    parent=score(folder / "parent.json", draw, draw["parent"], judges),
                    trial=score(folder / "revised.json", draw, draw["trial"], judges),
                    prior=regressions(folder, draw["trial"], judges))

    return dict(parent=initial["parent"], generator=initial["generator"], first=pair(first, initial),
                revision=pair(revision, final),
                revision_on_first=score(revision / "previous.json", initial, final["trial"], judges))


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("revision", type=Path)
    cli.add_argument("first", type=Path)
    args = cli.parse_args()
    print(json.dumps(review(args.revision, args.first), indent=2))
