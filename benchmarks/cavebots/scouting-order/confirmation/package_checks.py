"""Check the packaged replay and the four standard public game receipts."""

import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from measure import CASES, PINS, assess_recording, read, stock_brief
sys.path.insert(0, str(HERE.parents[2] / "crate-pushing/goal-check"))
from roster import compare_circuits, read_circuit


def inputs(folder):
    ledger = [json.loads(line) for line in (folder / "turns.jsonl").read_bytes().splitlines()]
    controls = [(row["frame"], row["tool"], row["params"]) for row in ledger]
    pictures = [item for packet in read(folder / "pictures.json") for item in packet["recent"]]
    return controls, pictures


def complete_clock(game, seconds):
    render = game["render_stats"]
    return (game["elapsed_s"] == seconds and game["picture_stats"]["drawn"] == 20 * seconds
            and not any(render[k] for k in ("input_timeouts", "hangs", "relaunch_reasons")))


def packaged_repeat(reference, repeat):
    scores = [assess_recording(folder, folder / "pictures", PINS["trial"], 90, *CASES["aug"], stock_brief)
              for folder in (reference, repeat)]
    old, new = inputs(reference), inputs(repeat)
    controls = sum(a == b for a, b in zip(old[0], new[0]))
    pictures = sum(a == b for a, b in zip(old[1], new[1]))
    clean = (all(s["clean"] and s["turns"] == 449 and s["camera_frames"] == 1796 for s in scores)
             and all(complete_clock(read(folder / "gga_run_details.json")["per_game_results"][0], 90)
                     for folder in (reference, repeat)))
    return dict(clean=clean, matching_controls=controls, matching_frames=pictures,
                qualifies=clean and controls == 449 and pictures == 1796)


def stock_report(stock):
    reference = HERE.parents[2] / "thrust-flight/stock"
    report = compare_circuits(read_circuit(reference, PINS["released"]), read_circuit(stock, PINS["trial"]))
    clocks = {game["game_id"]: complete_clock(game, 30)
              for game in read(stock / "gga_run_details.json")["per_game_results"]}
    others = all(row["qualifies"] and clocks[game] for game, row in report.items() if game != "cavebots")
    old, new = (report["cavebots"][k] for k in ("installed", "trial"))
    cave = (clocks["cavebots"] and old["clean"] and new["clean"] and old["seed"] == new["seed"] and old["unit"] == new["unit"]
            and old["value"] is not None and new["value"] is not None and new["value"] >= old["value"])
    return dict(games=report, complete_clocks=clocks, other_three_identical=others, cave_score_and_replies_preserved=cave,
                qualifies=others and cave)
