"""Compare each contestant with the original game decisions until the first change."""
import argparse
import json
from pathlib import Path
import subprocess
import sys

GAMES = ("deck-known-final", "deck-fresh-final", "smaller-candidate", "previous-fresh")


def replay(games, diagnostic, sdk, parent, trial, benchmark):
    result = {}
    for name, game in [*((n, games/n) for n in GAMES), ("november", diagnostic)]:
        rows = (game/"turns.jsonl").read_bytes().splitlines()
        result[name] = {"decisions": len(rows)}
        for role, module in (("parent", parent), ("trial", trial)):
            command = [sys.executable, str(benchmark), str(game), str(sdk),
                       "--worker", str(module), "--compare-until-change"]
            result[name][role] = json.loads(subprocess.check_output(command))
        assert result[name]["parent"]["matching_prefix"] == len(rows), name
    return result


if __name__ == "__main__":
    args = argparse.ArgumentParser(description=__doc__)
    for name in ("games", "diagnostic", "sdk", "parent", "trial", "benchmark"):
        args.add_argument(name, type=Path)
    print(json.dumps(replay(**vars(args.parse_args())), indent=2))
