"""Replay the revised notebook with only the stronger, two-picture charge target disabled."""

from argparse import ArgumentParser
import json
from pathlib import Path
import sys

from memory import replay


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("trial_camera", "trial_package", "kit", "output"):
        cli.add_argument(name, type=Path)
    args = cli.parse_args()
    package, kit = args.trial_package.resolve(), args.kit.resolve()
    sys.path[:0] = [str(package / "installed"), str(kit)]
    import agent

    agent.TerminalMazeExit.station_cost = staticmethod(lambda first, second: None)
    result = replay(
        args.trial_camera.resolve(), package, kit, compare=True, retries=True
    )
    result["intervention"] = (
        "Retain one point for an empty staircase. Suppress the two-picture resource distance."
    )
    args.output.write_text(json.dumps(result, indent=2) + "\n")
