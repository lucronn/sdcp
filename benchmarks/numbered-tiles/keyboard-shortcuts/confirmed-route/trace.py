"""Check the chosen routes and reproduce every candidate reply from original inputs."""
import argparse
import json
from pathlib import Path
from runpy import run_path

HERE = Path(__file__).resolve().parent


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ("game", "candidate", "kit", "output"):
        cli.add_argument(name, type=lambda s: Path(s).resolve())
    a = cli.parse_args()
    replay = run_path(str(HERE.parent / "native-route-pilot/trace.py"))["replay"]
    result = replay(a.game, a.candidate, a.kit, HERE.parent, builds=HERE / "builds.json")
    if result["matching_decisions"] != 449:
        raise ValueError("Candidate replay did not reproduce all 449 decisions")
    a.output.write_text(json.dumps(result, indent=2) + "\n")
    print(result["matching_decisions"], "matching replies;", len(result["comparisons"]), "route checks")
