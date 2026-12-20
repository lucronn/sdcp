"""Check which April 17 controls the frozen navigator reproduces with its stair override bypassed."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
REPLAY = run_path(str(HERE / "partial-readings/replay.py"))


def compare(book, kit):
    ids = run_path(str(HERE / "games.py"))["identities"]()
    assert sha256(book.read_bytes()).hexdigest() == ids["candidate"]
    opening = HERE / "partial-readings/april-17/opening-images.tar.xz"
    results = {}
    with TemporaryDirectory() as tmp:
        runtime = Path(tmp) / "notebook"
        REPLAY["build_runtime"](book, runtime)
        for role in ("parent", "candidate"):
            game = HERE / f"april-17-{role}.tar.xz"
            with REPLAY["archived_inputs"](game, opening) as inputs:
                served = json.loads((inputs / "served.json").read_bytes())
                assert served["notebook"] == ids[role] and served["agent"] == ids[role + "_agent"]
                by_mode = {}
                results[role] = dict(ledger_notebook=served["notebook"], modes=by_mode)
                for mode in ("frozen", "stair_override_bypassed"):
                    player = REPLAY["LOAD_PLAYER"](book, kit, runtime)
                    if mode == "stair_override_bypassed":
                        player.bank_adjacent_stairs = lambda cells, at, stairs, charge, proposed: proposed
                    run = REPLAY["replay_decisions"](player, ids["candidate"], inputs, kit, 11996)
                    by_mode[mode] = {key: run[key] for key in (
                        "status", "matching_turns", "partial_readings_used", "controls_sha256",
                        "frame", "recorded", "replayed") if key in run}
    return dict(date="2026-04-17", tested_notebook=ids["candidate"], ledgers=results)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("book", type=Path)
    parser.add_argument("kit", type=Path)
    print(json.dumps(compare(**vars(parser.parse_args())), indent=2))
