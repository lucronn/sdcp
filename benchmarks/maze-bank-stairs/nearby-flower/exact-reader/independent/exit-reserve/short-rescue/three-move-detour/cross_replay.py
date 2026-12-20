"""Run the new notebook against the three published game ledgers with complete replay inputs."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
QUAL = HERE.parent / "qualification"
PARTIAL = QUAL / "partial-readings"
REPLAY = run_path(str(PARTIAL / "replay.py"))


def check(book, kit):
    ids = json.loads((HERE / "identity.json").read_bytes())
    earlier = run_path(str(QUAL / "games.py"))["identities"]()
    april_opening = PARTIAL / "april-17/opening-images.tar.xz"
    games = ((QUAL / "april-17-parent.tar.xz", april_opening, earlier["parent"]),
             (QUAL / "april-17-candidate.tar.xz", april_opening, earlier["candidate"]),
             (PARTIAL / "april-reading-diagnostic.tar.xz", PARTIAL / "opening-images.tar.xz", earlier["candidate"]))
    results = {}
    with TemporaryDirectory() as tmp:
        runtime = Path(tmp) / "notebook"
        REPLAY["build_runtime"](book, runtime, expected=ids)
        assert sha256((runtime / "agent.py").read_bytes()).hexdigest() == ids["agent_sha256"]
        for archive, opening, recorded in games:
            with REPLAY["archived_inputs"](archive, opening) as inputs:
                served = json.loads((inputs / "served.json").read_bytes())
                assert served["notebook"] == recorded
                agent = REPLAY["LOAD_PLAYER"](book, kit, runtime)
                report = REPLAY["replay_decisions"](agent, ids["candidate"], inputs, kit, 11996)
                results[archive.name.removesuffix(".tar.xz")] = dict(recorded_notebook=recorded, tested=report)
    return results


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("book", "kit"):
        parser.add_argument(name, type=Path)
    print(json.dumps(check(**vars(parser.parse_args())), indent=2))
