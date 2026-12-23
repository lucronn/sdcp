"""Check that a diagnostic differs from the selected driver only at its registered reply."""

import sys
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path

from experiment import CASES, HERE, read
from pair import inspect
from score import parsed


def compare(case, original, player, kit):
    sys.path[:0] = [str(player), str(kit)]
    import agent

    assert (
        sha256(Path(agent.__file__).read_bytes()).hexdigest()
        == read(HERE / "builds.json")[case]["agent"]
    )
    new = inspect(original, "player", replay_only=True)["choices"]
    old = parsed(original, "turns.jsonl")
    assert len(new) == len(old) == 599
    changes = []
    for predicted, actual in zip(new, old, strict=True):
        assert (predicted["frame"], predicted["image"]) == (
            actual["frame"],
            actual["image_sha256"],
        )
        if predicted["choice"] != [actual["tool"], actual["params"]]:
            changes.append(predicted)
    target = read(HERE / "choices.json").get(case)
    if target:
        (change,) = changes
        assert (change["frame"], change["image"], change["choice"]) == (
            target["frame"],
            target["image"],
            target["replacement"],
        )
    else:
        assert not changes
    print(case, len(new), [r["frame"] for r in changes], flush=True)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("case", choices=CASES)
    for n in ("original", "player", "kit"):
        cli.add_argument(n, type=Path)
    a = cli.parse_args()
    compare(a.case, a.original.resolve(), a.player.resolve(), a.kit.resolve())
