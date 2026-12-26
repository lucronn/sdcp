"""Read original game pictures with labeled glyphs and match each legal swap to an accepted arrow."""
from argparse import ArgumentParser
from functools import partial
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import sys

from play import CASES, FIXTURE, HERE


def read(path):
    return json.loads(path.read_bytes())


def save(path, value):
    path.write_text(json.dumps(value, indent=2) + "\n")


def clock_evidence(game, seconds, decode, goal, won):
    pictures = read(game / "pictures.json")
    turns = [json.loads(v) for v in (game / "turns.jsonl").read_text().splitlines()]
    official, = read(game / "gga_run_details.json")["per_game_results"]
    cadence = official["cadence_stats"]
    seen, ticks = set(), []
    held_win = changed_after_win = unreadable_after_win = 0
    if not pictures or not pictures[0]["info"]:
        raise ValueError("The opening camera request omitted its instructions")
    for view in pictures:
        info = view["info"]
        if info is not None and (info.get("controls") != FIXTURE["CONTROLS"] or
                                 info.get("description") != FIXTURE["GOAL"] or "game_id" in info):
            raise ValueError("The participant received different instructions")
        for elapsed, key in view["recent"]:
            tick = round(elapsed * 20)
            ticks.append(tick)
            file = game / "pictures" / (key + ".jpg")
            if key not in seen:
                if sha256(file.read_bytes()).hexdigest() != key:
                    raise ValueError(f"Original picture differs at frame {tick}")
                seen.add(key)
        if won is not None and view["seconds"] >= won:
            board = decode(view["image"])
            if board == goal:
                held_win += 1
            else:
                held_win = 0
                if sorted(board) == list(range(len(goal))):
                    changed_after_win += 1
                else:
                    unreadable_after_win += 1
    clean_receipts = 0
    for action, later in zip(turns, turns[1:]):
        receipt = later["previous"] or {}
        if (receipt.get("ok") and receipt.get("tool") == action["tool"] and
                action["frame"] < receipt["run_frame"] <= receipt["received_frame"] <= later["frame"] and
                not any(receipt.get(k) for k in ("error", "dropped", "replaced", "notice"))):
            clean_receipts += 1
    expected_ticks = list(range(1, seconds*20-3))
    missing_ticks = sorted(set(expected_ticks) - set(ticks))
    clean = (ticks == expected_ticks and [t["frame"] for t in turns] == list(range(4, seconds*20, 4))
             and clean_receipts == len(turns)-1 and cadence["replies"] == len(turns)
             and official["picture_stats"]["drawn"] == seconds*20
             and not any(cadence[k] for k in ("refused", "replaced", "dropped", "relaunches", "reloads")))
    return dict(camera_frames=len(ticks), missing_camera_frames=missing_ticks, unique_pictures=len(seen),
                clean_observed_receipts=clean_receipts, seed=official["seed"], first_picture=pictures[0]["image"],
                consecutive_solved_readings=held_win, changed_after_win=changed_after_win,
                unreadable_after_win=unreadable_after_win, clean_clock=clean)


def measure(live, case, sdk, source, output, *, cases=CASES, study=HERE):
    sys.path[:0] = [str(sdk), str(source)]
    base = run_path(str(HERE.parent / "arrow-direction/measure.py"))
    glyphs = run_path(str(HERE.parent / "portable-digits/browser-regular/original_fixture.py"))
    cols, rows, seed, preference, seconds = cases[case]
    reader = {key: partial(glyphs[key], height=rows) for key in ("labels", "decode")}
    reference = base["template"](live, cols, reader, folder=live/f"{case}-reference/game", cells=cols*rows)
    goal = [*range(1, cols*rows), 0]
    output.mkdir(exist_ok=True, parents=True)
    results = {}
    all_turns = []
    for role in ("selected", "trial"):
        folder = live / (case + "-" + role)
        row, moves = base["score"](folder, cols, preference, role, reference, reader,
                                   study=study, cells=cols*rows, seconds=seconds)
        game = folder / "game"
        decoded = {}
        def decode(key):
            if key not in decoded:
                decoded[key] = reader["decode"]((game/"pictures"/(key+".jpg")).read_bytes(), cols, 840, reference)
            return decoded[key]
        evidence = clock_evidence(game, seconds, decode, goal, row["won_s"])
        row.pop("side")
        results[role] = dict(**row, **evidence)
        save(output / (role + "-swaps.json"), moves)
        all_turns.append([json.loads(l) for l in (game/"turns.jsonl").read_text().splitlines()])
    a,b = all_turns
    picture_matches = sum((x["frame"], x["image_sha256"]) == (y["frame"], y["image_sha256"]) for x,y in zip(a,b))
    same_moves = sum((x["frame"],x["tool"],x["params"]) == (y["frame"],y["tool"],y["params"]) for x,y in zip(a,b))
    first, trial = results["selected"], results["trial"]
    same_opening = all(first[key] == trial[key] for key in ("initial", "first_picture", "seed"))
    qualified = (same_opening and all(r["clean_clock"] and not r["faults"] and not r["dropped"] and not r["refused"]
                                      for r in results.values()) and trial["consecutive_solved_readings"] >= 2
                 and trial["changed_after_win"] == 0)
    if case == "square":
        qualified = qualified and same_moves == len(a) == len(b) and first["consecutive_solved_readings"] >= 2
    report = dict(case=case, columns=cols, rows=rows, shuffle=seed, seconds=seconds, runs=results,
                  identical_opening=same_opening, matching_live_moves=same_moves, matching_live_pictures=picture_matches,
                  scored_from_original_pictures=True, passed=qualified)
    save(output / "result.json", report)
    print(case, [(k,v["won_s"],v["confirmed_swaps"],v["clean_clock"],v["faults"][:1]) for k,v in results.items()], flush=True)
    return report


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("live", type=Path)
    p.add_argument("case", choices=("portrait", "landscape", "square"))
    for name in ("kit", "source", "output"):
        p.add_argument(name, type=Path)
    a = p.parse_args()
    measure(a.live.resolve(), a.case, a.kit.resolve(), a.source.resolve(), a.output.resolve())
