"""Play the registered Fifteen openings and recount each accepted move from the camera."""
from argparse import ArgumentParser
from hashlib import file_digest
import json
from pathlib import Path
from runpy import run_path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
BENCH = HERE.parents[2]
sys.path.insert(0, str(HERE.parent))
from experiment import export, measure, play, read, save
from native import stage_players, stage_upstream
from recount import camera_coverage

CASES = {"gap-a": (4, 4, 631784, "gap", 90), "gap-b": (4, 4, 631784, "gap", 90),
         "tile": (4, 4, 856219, "tile", 90), "fresh": (4, 4, 549173, "tile", 90)}


def score(live, case, kit, source, out):
    measured = measure(live, case, kit, source, out, cases=CASES, study=HERE)
    runs, routes = {}, {}
    for role, row in measured["runs"].items():
        game = live / f"{case}-{role}" / "game"
        turns = [json.loads(line) for line in (game/"turns.jsonl").read_bytes().splitlines()]
        coverage = camera_coverage(game)
        swaps = out / (role + "-swaps.json")
        routes[role] = [(s["before"], s["after"], s["key"]) for s in read(swaps)]
        first = turns[0]
        with swaps.open("rb") as stream:
            ledger = file_digest(stream, "sha256").hexdigest()
        runs[role] = dict(opening_frames=[t["frame"] for t in turns[:3]], opening_ms=first["relay_ms"],
                          first_tool=first["tool"], first_params=first["params"], first_receipt=turns[1]["previous"],
                          swap_record=ledger, camera=coverage, game=row)
    same_key = all(runs["trial"][k] == runs["selected"][k] for k in ("first_tool", "first_params"))
    trial = runs["trial"]
    checks = dict(
        same_opening_photo_and_board=measured["identical_opening"],
        same_opening_key=same_key and trial["first_tool"] == "press_key",
        same_ordered_swaps=bool(routes["trial"]) and routes["trial"] == routes["selected"],
        both_solved=all(r["game"]["won_s"] is not None and r["game"]["final"] == [*range(1,16),0]
                        and r["game"]["consecutive_solved_readings"] >= 2 and not r["game"]["changed_after_win"]
                        and not r["game"]["unreadable_after_win"] for r in runs.values()),
        faithful_moves=all(not r["game"]["faults"] and not r["game"]["dropped"] and not r["game"]["refused"]
                           and r["game"]["clean_observed_receipts"] == r["game"]["turns"]-1 for r in runs.values()),
        complete_cameras=all(r["camera"]["unique_frames"] == 1796 and not r["camera"]["missing_camera_frames"]
                             for r in runs.values()),
        prepared_second_turn=trial["opening_frames"][:2] == [4,8],
        prepared_full_clock=trial["game"]["clean_clock"] and trial["camera"]["decisions"] == 449
                            and trial["camera"]["recent"] == 1796 and not trial["camera"]["missing_decisions"])
    result = dict(case=case, shuffle=CASES[case][2], runs=runs, checks=checks, passed=all(checks.values()))
    save(out/"comparison.json", result)
    return result


def main():
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("root", type=lambda p: Path(p).resolve())
    cli.add_argument("case", choices=[*CASES, "stock"])
    for key in ("upstream", "kit", "selected", "trial"):
        cli.add_argument("--" + key, type=lambda p: Path(p).resolve())
    args = cli.parse_args()
    root, case = args.root, args.case
    supplied = [args.kit, args.selected, args.trial]
    if any(supplied) and not all(supplied):
        cli.error("Local staging needs --kit, --selected and --trial")
    local = all(supplied)
    if local and case != "stock" and not args.upstream:
        cli.error("Provide the local upstream Fifteen files")
    root.mkdir(parents=True, exist_ok=False)
    if local:
        selected, trial, kit, evidence = args.selected, args.trial, args.kit, root/"evidence"
        evidence.mkdir()
    else:
        selected, trial, kit, evidence = stage_players(root, HERE, "test_prepared_tiles.py")
    if case == "stock":
        script = BENCH / "unfamiliar-paddle/changed-outlines/rail-scanlines/stock.py"
        subprocess.run([sys.executable, script, root/"stock", "--kit", kit, "--candidate", trial,
                        "--expected-notebook", read(HERE/"package.json")["notebook"], *([] if local else ["--saves"])], check=True)
        pack = run_path(str(BENCH/"mixed-practice-roster/evidence.py"))["archive"]
        pack(root/"stock/records", evidence/(("mac" if local else "ubuntu") + "-stock.tar.gz"))
        return
    upstream = args.upstream if local else stage_upstream(root)
    roles = ("selected", "trial") if case in ("gap-a", "fresh") else ("trial", "selected")
    live = root/"games"
    for role in (*roles, "reference"):
        play(live, upstream, kit, trial if role == "trial" else selected, case, role, cases=CASES, study=HERE)
    export(live, case, evidence/(case + ".tar.gz"))
    result = score(live, case, kit, selected/"installed", evidence/case)
    print(result["checks"], flush=True)
    if not result["passed"]:
        raise SystemExit("See the first-run archive and the individual checks in comparison.json")


if __name__ == "__main__":
    main()
