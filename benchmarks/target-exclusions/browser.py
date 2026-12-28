"""Run the published moving-target game with one additional exclusion sentence."""

import argparse
from hashlib import sha256
from importlib.util import module_from_spec, spec_from_file_location
from itertools import pairwise
import json
from pathlib import Path


PARENT = "aed52b7748489191d4bcdafab4c85e35f71b2f87e7722a3ee3314375e419e84f"
RUNNER = "042af41df65df69f424f67869caa63df61641bac895a9674bfdbc9ccb1786858"
REFEREE = "2d1d9e0b4da1003a2cdf034ed9db4266c33bc3850fd25f2ccc601beca49f91cf"
# Published aim inputs, with only games.json updated for the sentence below.
# Canonicalize with sorted JSON keys and omit the notebook, which varies by run.
INPUTS = "dd74b623dea2908e8f9ad0276cfbe30873bfaf30833ec3ab639313f554f0aec1"
# The exact pre-click JPEG from the published pointer-openings/aim.json.
TITLE = "6ebbecf0ce7418d64a8928e833d037a62446a91fa71afa68dd0b9752b6a826be"


def load(benchmarks):
    runner = benchmarks / "pointer-openings/play_openings.py"
    referee = benchmarks / "directed-drags/play_drops.py"
    if sha256(runner.read_bytes()).hexdigest() != RUNNER or sha256(referee.read_bytes()).hexdigest() != REFEREE:
        raise ValueError("The published runner or referee changed")
    spec = spec_from_file_location("play_openings", runner)
    game = module_from_spec(spec)
    spec.loader.exec_module(game)
    game.GAMES["aim"]["description"] += " Avoid green targets."
    return game, game.load_referee(benchmarks)


def measure(game, ref, folder):
    inputs = ref.read(folder / "inputs.json")
    settings = {key: value for key, value in inputs.items() if key != "notebook"}
    if sha256(json.dumps(settings, sort_keys=True).encode()).hexdigest() != INPUTS:
        raise ValueError("Expected the frozen organizer, recorder, fixture and practice settings")
    result = game.measure(ref, "aim", folder, inputs)
    recording = folder / "game"
    detail, = ref.read(recording / "gga_run_details.json")["per_game_results"]
    render = detail["render_stats"]
    cadence = detail["cadence_stats"]
    turns = list(map(json.loads, (recording / "turns.jsonl").read_bytes().splitlines()))
    pictures = ref.read(recording / "pictures.json")
    accepted = 0
    for previous, row in pairwise(turns):
        ack = row["previous"]
        if (ref.confirmed(previous, row) and not ack.get("refused")
                and previous["frame"] <= ack["run_frame"] <= ack["received_frame"] < row["frame"]):
            accepted += 1
    result["accepted_receipts"] = accepted
    result["rendered"] = detail["picture_stats"]["drawn"]
    result["title_pictures"] = sum(key == TITLE for packet in pictures for _, key in packet["recent"])
    result["failures"].update(
        clock=result["steps"] != 149 or result["receipts"] != 148 or result["pictures"] != 596
              or result["rendered"] != 600 or render["wall_capped_s"] is not None,
        gateway=bool(detail["action_errors"] or detail["dropped"] or render["hangs"]
                     or any(cadence[k] for k in ("refused", "dropped", "reloads", "relaunches"))),
        invalid_receipts=bool(turns[0]["previous"]) or accepted != 148,
    )
    result["misses"] = result["lamps"].count("M")
    result["unverified_shots"] = len(result["shots"]) - result["verified"]
    # A complete control can record a failure to start. Leave both failures visible.
    failures = {key for key, value in result["failures"].items() if value}
    result["control_stayed_on_title"] = (
        result["notebook"] == PARENT and failures == {"opening_failed", "incomplete_course"}
        and result["title_pictures"] == 596 and result["actions"] == {"skip": 149} and cadence["skipped"] == 149
        and all(row["params"] == {} for row in turns)
        and not result["opening"]["verified"] and not result["lamps"] and not result["shots"] and not result["verified"]
    )
    result["recording_valid"] = not failures or result["control_stayed_on_title"]
    return result, turns, pictures


def compare(args, game, ref):
    old, before, left = measure(game, ref, args.before)
    new, after, right = measure(game, ref, args.after)
    if old["notebook"] != PARENT or new["notebook"] == PARENT:
        raise ValueError("Expected the selected control and a distinct trial")
    if any(old[key] != new[key] for key in ("browser", "seed", "seconds", "first_picture")):
        raise ValueError("Different browser, seed, duration or starting picture")
    # Compare all four pictures in each packet, including the packet that changed the reply.
    change = None
    matched = 0
    for a, b, first, second in zip(before, after, left, right, strict=True):
        if first["recent"] != second["recent"]:
            raise ValueError(f"Camera differed before the action at frame {a['frame']}")
        matched += len(first["recent"])
        if (a["tool"], a["params"]) != (b["tool"], b["params"]):
            change = a["frame"]
            break
    clean = old["recording_valid"] and new["recording_valid"]
    passed = clean and new["verified"] == len(new["shots"]) == 14 and old["verified"] < 14
    report = dict(game="aim", description=game.GAMES["aim"]["description"], control=old, candidate=new,
                  matching_pictures=matched, first_changed_reply=change, eligible=clean, passed=passed)
    output = args.after / "comparison.json"
    if output.exists():
        if ref.read(output) != report:
            raise ValueError("Saved comparison disagrees with the recordings")
    else:
        ref.write(output, report)
    print(json.dumps(report))
    if not clean:
        raise SystemExit(2)
    if not passed:
        raise SystemExit(1)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    play = commands.add_parser("play")
    play.set_defaults(name="aim")
    for name in ("runs", "benchmarks", "notebook", "output"):
        play.add_argument(name, type=Path)
    check = commands.add_parser("check")
    check.add_argument("benchmarks", type=Path)
    check.add_argument("output", type=Path)
    judge = commands.add_parser("compare")
    for name in ("benchmarks", "before", "after"):
        judge.add_argument(name, type=Path)
    args = parser.parse_args()
    game, ref = load(args.benchmarks)
    if args.command == "compare":
        compare(args, game, ref)
    else:
        if args.command == "play":
            game.play(args, ref)
        result, _, _ = measure(game, ref, args.output)
        print(json.dumps(result))
        if not result["recording_valid"]:
            raise SystemExit(2)


if __name__ == "__main__":
    main()
