"""Freeze the first two lateral ticks of each recorded three-tick turn."""

from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
import json
import sys
from experiment import HERE, PREVIOUS, ROADS, read
from score import keys_at, parsed


def register(originals, player, kit):
    sys.path[:0] = [str(player), str(kit)]
    import agent

    assert (
        sha256(Path(agent.__file__).read_bytes()).hexdigest()
        == read(PREVIOUS / "builds.json")["release"]["agent"]
    )
    rows = read(PREVIOUS / "results.json")["roads"]
    out = {}
    for road in ROADS:
        row = rows[road]
        (event,) = row["events"]
        folder = originals / row["selected"] / road
        old, longer = [folder / (road + "-" + r) for r in ("release", "trial")]
        f = event["frame"]
        turn = next(t for t in parsed(old, "turns.jsonl") if t["frame"] == f)
        raw = (old / "pictures" / (event["image"] + ".jpg")).read_bytes()
        assert sha256(raw).hexdigest() == turn["image_sha256"] == event["image"]
        assert (
            row["seed"]
            == read(HERE / "targets.json")[road]
            == read(old / "practice.json")["practice_racing_layout"]["seed"]
        )
        original = keys_at(old, f)
        full = keys_at(longer, f)
        assert full == [agent_key(x) for x in event["trial"]]
        first = full.index(["ArrowLeft"])
        assert full[first : first + 3] == [["ArrowLeft"]] * 3
        for size, role in ((1, "one"), (2, "two")):
            new = [k if first <= i < first + size else [] for i, k in enumerate(full)]
            effect = f + 5 + next(i for i in range(4) if original[i] != new[i])
            out[role + "-" + road] = {
                "frame": f,
                "image": event["image"],
                "initial": [turn["tool"], turn["params"]],
                "replacement": ["sequence", {"steps": agent.race_key_steps(new)}],
                "original_keys": original,
                "longer_keys": full,
                "replacement_keys": new,
                "effect": effect,
            }
    return out


def agent_key(code):
    return ([], ["ArrowLeft"], ["ArrowRight"], ["ArrowUp"], ["ArrowDown"])[code]


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    for key in ("originals", "player", "kit"):
        p.add_argument(key, type=Path)
    p.add_argument("--check", action="store_true")
    a = p.parse_args()
    data = register(a.originals.resolve(), a.player.resolve(), a.kit.resolve())
    path = HERE / "choices.json"
    if a.check:
        assert data == read(path)
    else:
        path.write_text(json.dumps(data, indent=2) + "\n")
