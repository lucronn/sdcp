"""Run the frozen notebook on earlier recordings or its own three live-game recordings."""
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
OPENINGS = {
    "april-17": PARTIAL / "april-17/opening-images.tar.xz",
    "april-24": PARTIAL / "opening-images.tar.xz",
    "september-16": HERE / "september-opening-pictures.tar.xz",
}


def check(book, kit, own=False):
    if not (kit / "games.json").is_file():
        raise ValueError("Supply the unpacked organizer directory containing games.json")
    ids = json.loads((HERE / "identity.json").read_bytes())
    earlier = run_path(str(QUAL / "games.py"))["identities"]()
    if own:
        games = [(HERE / f"three-move-detour-{board}.tar.xz", opening, ids["candidate"])
                 for board, opening in OPENINGS.items()]
    else:
        games = ((QUAL / "april-17-parent.tar.xz", OPENINGS["april-17"], earlier["parent"]),
                 (QUAL / "april-17-candidate.tar.xz", OPENINGS["april-17"], earlier["candidate"]),
                 (PARTIAL / "april-reading-diagnostic.tar.xz", OPENINGS["april-24"], earlier["candidate"]))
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
                report = REPLAY["replay_decisions"](agent, ids["candidate"], inputs, kit, 11996, measure_images=own)
                result = dict(recorded_notebook=recorded, tested=report)
                if own and opening == OPENINGS["september-16"]:
                    agent = REPLAY["LOAD_PLAYER"](book, kit, runtime)
                    result["without_partial"] = REPLAY["replay_decisions"](
                        agent, ids["candidate"], inputs, kit, 11996, omit_partial=True, measure_images=True)
                results[archive.name.removesuffix(".tar.xz")] = result
    return results


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("book", "kit"):
        parser.add_argument(name, type=Path)
    parser.add_argument("--own", action="store_true", help="Replay the three newly recorded first attempts")
    print(json.dumps(check(**vars(parser.parse_args())), indent=2))
