"""Replay the guarded player's actual choices or query it on a recorded decision of its predecessor."""

import argparse
import json
from pathlib import Path
import runpy
import sys
import tarfile
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent


def replay(first, module, sdk, name, frame=None):
    sys.path.insert(0, str(first))
    from audit import assemble

    sys.path[:0] = [str(module), str(sdk)]
    from card_pairs import CardPairs

    role, board = name.split("-")
    parent = (first if board == "a" else HERE) / ("parent-" + board)
    folder = parent if role == "parent" else HERE / name
    base = parent / "capture.tar.gz" if role == "trial" else None
    if frame is not None:
        if (name, frame) not in [("trial-a", 84), ("trial-a", 264)]:
            raise ValueError(
                "The two conditional checks use the original early-reading trial on shuffle A"
            )
        folder = first / "trial-a"
    readings = []
    if role == "trial":
        guarded = CardPairs.early_choice_supported

        def observed(self, cell, hidden, face):
            tick = round(self.last_observation * 20)
            if frame is not None and tick != frame:
                # Recreate the earlier trial's own actions up to the decision being queried.
                return True
            supported = guarded(self, cell, hidden, face)
            readings.append(dict(frame=tick, cell=cell, supported=supported))
            return supported

        CardPairs.early_choice_supported = observed
    worker = runpy.run_path(
        str(first.parents[1] / "animated-number-merge/benchmark.py")
    )["worker"]
    with TemporaryDirectory() as tmp:
        work = Path(tmp)
        archive = work / "game.tar"
        assemble(folder, base, archive)
        with tarfile.open(archive) as bundle:
            bundle.extractall(work, filter="data")
        result = worker(work, sdk, module, frame // 4 if frame else None, True)
    if frame is None:
        assert result["first_change"] is None and result["matching_prefix"] == 299
    return dict(game=name, at=frame, readings=readings, **result)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("game")
    cli.add_argument("sdk", type=Path)
    cli.add_argument("module", type=Path)
    cli.add_argument("--first", type=Path, default=HERE.parent)
    cli.add_argument("--at", type=int)
    args = cli.parse_args()
    print(
        json.dumps(
            replay(
                args.first.resolve(),
                args.module.resolve(),
                args.sdk.resolve(),
                args.game,
                args.at,
            ),
            indent=2,
        )
    )
