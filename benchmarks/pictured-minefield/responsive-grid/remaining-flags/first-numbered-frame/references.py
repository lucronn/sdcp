"""Compare complete numbered-tile and flag alphabets within the same font environment."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys


def digest(data):
    return sha256(json.dumps(data, separators=(",", ":"), sort_keys=True).encode()).hexdigest()


def snapshot(source):
    sys.path.insert(0, str(source.resolve()))
    from agent import number_models
    from minefield import counter_alphabet
    flags = {key: sorted(forms) for key, forms in counter_alphabet().items()}
    numbers = {side: number_models(side) for side in (0, 3, 4)}
    return {"flags": {"characters": len(flags), "sha256": digest(flags)},
            "numbers": {side: {"count": len(models), "sha256": digest(models)}
                        for side, models in numbers.items()}}


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("original", type=Path)
    cli.add_argument("candidate", type=Path, nargs="?")
    args = cli.parse_args()
    if args.candidate is None:
        result = snapshot(args.original)
    else:
        results = [json.loads(subprocess.check_output([sys.executable, __file__, path]))
                   for path in (args.original, args.candidate)]
        if results[0] != results[1]:
            raise ValueError(results)
        result = {"identical": True, "models": results[0]}
    print(json.dumps(result, indent=2))
