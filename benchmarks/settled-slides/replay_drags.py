"""Replay the 112 frozen drag-transfer layouts against a specified notebook."""
from argparse import ArgumentParser
from hashlib import sha256
from itertools import permutations
import json
from pathlib import Path
from random import Random
import sys

from PIL import __version__ as pillow_version

siblings = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(siblings / name) for name in ("kaggle_drags", "directed-drags")]
import transfer
from assignments import COLORS, FPS, GRID, digest, play


SEED = 2026122807
# Ordered [instruction, JPEG SHA-256] pairs in the original transfer report.
SCENES_SHA256 = "4b3ab7d06a4d22d3e0cc020453fd6bfd398d69e311c9ecee65f52656adc31236"


def layouts():
    rng = Random(SEED)
    pairs = list(permutations(COLORS, 2)) * 2
    rng.shuffle(pairs)
    for source, target in pairs:
        size, sprites, jpeg = transfer.scene(rng, source, target)
        item, receiver = rng.choice(transfer.OBJECTS)
        description = f"Drag the {source} {item} into the {target} {receiver}."
        yield size, sprites, jpeg, description


def main():
    cli = ArgumentParser(description=__doc__)
    for name in ("build", "kit", "output"):
        cli.add_argument(name, type=Path)
    cli.add_argument("--sha256", required=True, help="Expected SHA-256 of sdcp-contest.ipynb")
    args = cli.parse_args()
    sys.path.insert(0, str(args.kit.resolve()))
    episodes = []
    with transfer.frozen(args.build, args.kit, args.sha256) as player:
        for size, sprites, jpeg, description in layouts():
            replies = play(player, size, jpeg, description, transfer.CONTROLS)
            episodes.append(dict(size=size, sprites=sprites, jpeg=sha256(jpeg).hexdigest(),
                                 description=description, **transfer.score(replies, sprites)))

    manifest = [[row["description"], row["jpeg"]] for row in episodes]
    scenes = sha256(json.dumps(manifest, separators=(",", ":")).encode()).hexdigest()
    summary = transfer.summarize(episodes)
    summary["matched_scenes"] = scenes == SCENES_SHA256
    summary["passed"] = (summary["matched_scenes"] and summary["hits"] == 112
                         and not summary["late"] and all(
                             [r["tool"] for r in row["replies"]] == ["drag"] + ["skip"] * 9
                             for row in episodes))
    report = dict(notebook=args.sha256, seed=SEED, scenes_sha256=scenes, fps=FPS, grid=GRID,
                  controls=transfer.CONTROLS, referee=digest(Path(__file__)),
                  transfer=digest(Path(transfer.__file__)), assignments=digest(Path(transfer.assignments.__file__)),
                  sdk={n: digest(args.kit / "gga" / n) for n in ("protocol.py", "inputs.py", "lockstep.py")},
                  python=sys.version.split()[0], pillow=pillow_version, summary=summary, episodes=episodes)
    with args.output.open("x") as output:
        print(json.dumps(report, indent=2), file=output)
    print(json.dumps(summary))
    if not summary["passed"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
