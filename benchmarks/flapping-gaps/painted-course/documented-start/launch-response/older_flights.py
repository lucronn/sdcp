"""Play both previously regressed courses, verify the wire requests, and count their scores."""
from pathlib import Path
import json
import subprocess
import sys
from trials import BENCH, HERE, STUDY, load


def run(root, prior_games, originals, sdk, candidate, *, play=False):
    flight = STUDY.parent
    cases = load(flight/"court-and-opening/flap-window/cases.json")
    sys.path[:0] = [str(flight/"court-and-opening"), str(sdk),str(BENCH/"unfamiliar-paddle")]
    from scores import digit_templates,fixed_counter
    from camera_replay import camera_turns
    from kaggle_evaluation.core.relay import Client
    serialize = Client("127.0.0.1").serialize_request
    digits = digit_templates(originals/"dev-3")
    prior = load(HERE.parent/"older-live.json")
    pin = load(HERE/"package.json")["notebook"]
    results = {}
    for case in cases:
        name = case["name"]
        if name not in prior or prior[name]["selected"]["peak"] <= prior[name]["shared-start"]["peak"]:
            continue
        fixture = prior_games/(name+"-kit")
        game = root/(name+"-revised")
        if play and not game.exists():
            cmd = [sys.executable,BENCH/"unfamiliar-paddle/play.py",candidate/"installed",fixture,
                candidate/"sdcp-contest.ipynb",game,"course","--day",case["day"],"--seed-salt",
                case["salt"],"--minutes",".5","--reuse-camera",originals/(name+"-after")/"pictures"]
            with (root/(name+"-revised.log")).open("x") as out:
                subprocess.run(cmd,check=True,stdout=out,stderr=subprocess.STDOUT)
        record = load(game/"practice.json")
        old = originals/(name+"-after")
        if (record["notebook_sha256"],record["practice_date"],record["practice_seed_salt"],record["seed"]) != (
                pin,case["day"],case["salt"],prior[name]["selected"]["seed"]):
            raise ValueError(f"Incorrect original course or notebook on {name}")
        if load(game/"pictures.json")[0]["recent"][0] != load(old/"pictures.json")[0]["recent"][0]:
            raise ValueError(f"Different opening camera on {name}")
        count = sum(1 for _ in camera_turns(game,record["steps"],serialize))
        scores = fixed_counter(game,digits)
        results[name] = {"prior_selected":prior[name]["selected"]["peak"],"prior_experiment":prior[name]["shared-start"]["peak"],
            "revised":scores,"seed":record["seed"],"wire_decisions":count,
            "failures":{k:record[k] for k in ("dropped","refused","agent_errors")}}
        print(name,scores["peak"],file=sys.stderr,flush=True)
    return results


if __name__ == "__main__":
    from argparse import ArgumentParser
    cli = ArgumentParser(description=__doc__)
    for key in ("root","prior_games","originals","sdk","candidate"):
        cli.add_argument(key,type=Path)
    cli.add_argument("--play",action="store_true")
    print(json.dumps(run(**vars(cli.parse_args())),indent=2))
