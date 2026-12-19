"""Check the served contestant against the archived Snake, Breakout and Pong decisions."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
BENCH = HERE.parents[1]
sys.path.insert(0, str(BENCH / "growing-trail/long-games"))
from archived_trail_player import contents, gateway_observations


def run(runtime, kit):
    ids = json.loads((HERE / "identity.json").read_bytes())
    sys.path[:0] = [str(runtime), str(kit)]
    from agent import Agent

    for module, name in (("agent.py", "agent"), ("falling_blocks.py", "module")):
        assert sha256((runtime / module).read_bytes()).hexdigest() == ids[name]
    cases = {
        "Snake": (
            BENCH / "growing-trail/vacated/trial-holdout.tar.xz",
            "growing_trail",
        ),
        "Breakout": (BENCH / "unfamiliar-paddle/longer/short-a.tar.xz", "paddle"),
        "Pong": (BENCH / "unfamiliar-paddle/longer/short-b.tar.xz", "paddle"),
    }
    outcomes = {}
    for game, (archive, module) in cases.items():
        files = contents(archive)
        served = json.loads(files["served.json"])
        assert (
            sha256((runtime / (module + ".py")).read_bytes()).hexdigest()
            == served[module]
        )
        catalog, observed = gateway_observations(files)
        participant = Agent()
        count = 0
        for obs, row in observed:
            reply = participant.step(obs, catalog)
            assert (reply.tool, reply.params) == (row["tool"], row["params"]), (
                game,
                obs.frame,
            )
            count += 1
        outcomes[game] = dict(
            matched=count, archive_sha256=sha256(archive.read_bytes()).hexdigest()
        )
    return dict(trial=ids["candidate"], games=outcomes)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("runtime", type=Path)
    cli.add_argument("kit", type=Path)
    args = cli.parse_args()
    print(json.dumps(run(args.runtime.resolve(), args.kit.resolve()), indent=2))
