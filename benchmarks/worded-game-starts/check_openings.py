"""Start a fresh policy partway through each recorded game and replay the original scene."""
import argparse
import json
import sys
from pathlib import Path

from results import Episode, HERE, read


def replay(player, kit):
    sys.path[:0] = [str(player.resolve()), str(kit.resolve())]
    from gga.protocol import Observation
    from agent import UnfamiliarGame
    from hashlib import sha256
    identity = read(HERE / "identity.json")
    assert sha256((player / "agent.py").read_bytes()).hexdigest() == identity["trial_source"]
    report = {}
    for game in ("blocks","bricks"):
        run = Episode(HERE / (game+"-trial"), identity["trial"])
        result = read(HERE / "results.json")[game]["trial"]
        at = result["verified_movement_s"]
        if at is None:
            report[game] = {"evidence": "No confirmed motion in the original run."}
            continue
        start = next(i for i,p in enumerate(run.packets) if p["seconds"] >= at)
        info = run.packets[0]["info"]
        brief = info["controls"]
        cases = {"already_playing": (start,brief),
                 "negated": (0,"Do not press Space to start."),
                 "restart_only": (0,"Space restarts the game."),
                 "conflicting": (0,"Press Enter to play. Space starts a new game.")}
        checks = {}
        for case,(index,controls) in cases.items():
            fresh = UnfamiliarGame()
            inputs = []
            for i,pkt in enumerate(run.packets[index:index+8],1):
                photo = pkt["image"]
                obs = Observation(image=run.images[photo], elapsed_s=i/5,
                                  info={**info,"controls":controls}, frame=i*4, held=pkt["held"],
                                  frames=[(i/5 + (t-pkt["seconds"]),run.images[k]) for t,k in pkt["recent"]])
                tool,args = fresh.decide(obs)
                assert not (tool == "press_key" and args.get("key") in {"Space","Enter"})
                inputs.append(dict(frame=pkt["frame"],picture=photo,tool=tool,params=args))
            if case == "already_playing":
                assert fresh.started
            checks[case] = inputs
        report[game] = checks
    return report


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("player",type=Path)
    cli.add_argument("kit",type=Path)
    cli.add_argument("--check",action="store_true")
    args = cli.parse_args()
    report = replay(args.player,args.kit)
    if args.check:
        assert report == read(HERE / "opening-checks.json")
    print(json.dumps(report,indent=2))
