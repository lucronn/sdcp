"""Audit native game receipts and apply the criteria recorded before play."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import sys
from zipfile import Path as CameraPath

from native import FRESH, HERE, SEEDS

shared = run_path(str(HERE.parent / "late-departures/verify.py"))
read = shared["read"]
ROLES = shared["ROLES"]
STARTERS = shared["STARTERS"]
READER = read(HERE.parent / "stripe-followup/scores/tested.json")["practice_notebook.py"]


def check_game(folder, run, case, source, kit):
    assert sha256((source / "practice_notebook.py").read_bytes()).hexdigest() == run["practice_reader"] == READER
    audit = shared["audit_record"](folder, run, case, source, kit, study=HERE, seeds=SEEDS)
    if run["game"] != "off_line":
        return audit

    from agent import track_image
    from practice_notebook import racing_samples
    from race_score import RaceScores, read_race_score

    turns = [json.loads(row) for row in (folder / "turns.jsonl").read_bytes().splitlines()]
    pictures = {round(t * 20): key for packet in read(folder / "pictures.json") for t, key in packet["recent"]}
    extra = 0
    for turn in turns:
        for index, item in enumerate(turn.get("race_finish", ()), 1):
            tick = item["frame"]
            assert tick == turn["frame"] - 4 + index and tick < turn["frame"]
            key = pictures[tick]
            jpeg = (folder / "pictures" / (key + ".jpg")).read_bytes()
            assert sha256(jpeg).hexdigest() == item["image_sha256"] == key
            assert read_race_score(track_image(jpeg)) == (item["screen"], item["score"])
            extra += 1
    scores = RaceScores()
    for sample in racing_samples(turns):
        scores.observe(*sample)
    photo = run["peak"]["picture"]
    assert scores.peak == {k: photo[k] for k in ("frame", "screen", "score")}
    assert scores.summary() == read(folder / "practice.json")["racing"]
    audit["extra_pictures_read"] = extra
    return audit


def compare_pair(folder, game):
    pair = shared["compare_pair"](folder, game, study=HERE, seeds=SEEDS, require_stock_gain=False)
    peaks = []
    first_crashes = []
    for role in ROLES:
        record = read(folder / f"{role}-{game}.json")
        audit = read(folder / f"{role}-{game}.audit.json")
        replies = 2999 if game == "off_line" else 149
        replay = record["replay"]
        pair["passed"] = pair["passed"] and (
            record["practice_reader"] == READER
            and replay["status"] == "matched" and replay["mode"] == "original"
            and replay["verified_requests"] == replay["matching_controls"] == audit["native_replies"] == replies
            and audit["pictures_verified"] == replies * 4
        )
        if game == "off_line":
            race = audit["race"]
            peaks.append(race["best"])
            first_crashes.append(race["crashes"][0]["frame"] if race["crashes"] else None)
            pair["passed"] = pair["passed"] and (
                race["peak_picture_verified"]
                and race["completed_scores"] == record["race"]["crash_scores"]
                and race["best"] == record["peak"]["picture"]["score"]
            )
    if game == "off_line":
        pair["first_crash"] = first_crashes
        pair["all_picture_peaks"] = peaks
        pair["scores_agree"] = pair["scores"] == peaks
        pair["passed"] = pair["passed"] and pair["scores_agree"]
        if folder.name == "stock":
            pair["passed"] = (pair["passed"] and pair["scores"][1] >= 3530
                              and pair["green"][1] >= 11745 and pair["crashes"][1] == 0)
    return pair


def compare(root):
    roads = {case: compare_pair(root / case, "off_line") for case in ("crash", "stock", *FRESH)}
    starters = {game: compare_pair(root / "starters", game) for game in STARTERS}
    openings = [r["opening"] for r in roads.values()]
    distinct = all(openings) and len(set(openings)) == len(roads)
    wins = [name for name in FRESH if roads[name]["scores"][1] > roads[name]["scores"][0]]
    passed = distinct and bool(wins) and all(r["passed"] for r in (*roads.values(), *starters.values()))
    return dict(order=ROLES, reader=READER, roads=roads, starters=starters,
                distinct_openings=distinct, fresh_wins=wins, qualified=passed)


def recheck(root, case, source, kit):
    sys.path.insert(0, str(HERE.parent / "stripe-followup"))
    from check_finish import paired_cameras

    folder = root / case
    for game in STARTERS if case == "starters" else ("off_line",):
        with paired_cameras(read(folder / (game + "-archive.json"))) as archive:
            for role in ROLES:
                camera = CameraPath(archive, at=f"{role}/{game}/")
                record = read(folder / f"{role}-{game}.json")
                actual = check_game(camera, record, case, source, kit)
                assert actual == read(folder / f"{role}-{game}.audit.json")
                print(case, game, role, actual["pictures_verified"], file=sys.stderr)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("results", type=Path)
    parser.add_argument("--recheck", nargs=2, metavar=("READER", "KIT"), type=Path)
    args = parser.parse_args()
    if args.recheck:
        reader, kit = (path.resolve() for path in args.recheck)
        for case in SEEDS:
            recheck(args.results, case, reader, kit)
    print(json.dumps(compare(args.results), indent=2))
