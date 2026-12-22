"""Check the five registered native game pairs from the organizer receipts and original JPEGs."""
from argparse import ArgumentParser
from functools import lru_cache
from hashlib import sha256
from io import BytesIO
import gzip
import json
from pathlib import Path
import sys
import tarfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from compare import check
from geometry import load_reader
from referee import letters, opening_bounds, rgb, tiles
from play import settings


def score_actions(folder, score):
    """Follow each click to the next distinct board or to a loss on the supplied camera."""
    with tarfile.open(fileobj=BytesIO(gzip.decompress((folder / "game.tar.gz").read_bytes())), mode="r:") as archive:
        packets = json.load(archive.extractfile("pictures.json"))
        turns = [json.loads(line) for line in archive.extractfile("turns.jsonl")]
        actual = json.load(archive.extractfile("practice.json"))
        clock = {round(t*20): key for packet in packets for t, key in packet["recent"]}
        xs, ys = opening_bounds(rgb((folder / "opening.jpg").read_bytes()))

        @lru_cache(maxsize=None)
        def board(key):
            data = archive.extractfile("pictures/" + key + ".jpg").read()
            assert sha256(data).hexdigest() == key
            return tiles(rgb(data), xs, ys)

        clicks = [i for i, turn in enumerate(turns) if turn["tool"] == "click"]
        moves = []
        for j, i in enumerate(clicks):
            turn = turns[i]
            before = board(packets[i]["image"])
            x, y = turn["params"]["x"], turn["params"]["y"]
            ack = turns[i+1]["previous"]
            assert ack["tool"] == "click" and ack["ok"] and not ack.get("dropped")
            applied = ack["run_frame"]
            last = turns[clicks[j+1]]["frame"] if j+1 < len(clicks) else max(clock)
            response = None
            for f in range(applied, last+1):
                if f not in clock:
                    continue
                if f > score["last_scored_frame"]:
                    ending = "terminal loss" if "loss" in score["headings"] else "unclassified ending"
                    response = dict(kind=ending, frame=f)
                    break
                after = board(clock[f])
                if after != before:
                    marks = [n for n,(a,b) in enumerate(zip(before,after,strict=True)) if a!="flag" and b=="flag"]
                    opened = sum(a!="open" and b=="open" for a,b in zip(before,after,strict=True))
                    response = dict(frame=f, new_flags=marks, newly_opened=opened)
                    break
            col = next((n for n in range(len(xs)-1) if xs[n]<=x<xs[n+1]), None)
            row = next((n for n in range(len(ys)-1) if ys[n]<=y<ys[n+1]), None)
            square = row*10+col if row is not None and col is not None else None
            item = dict(frame=turn["frame"], seconds=turn["frame"]/20, click=[x,y], square=square, applied=applied,
                        open_before=before.count("open"), flags_before=before.count("flag"), response=response)
            if square is not None and response and response.get("new_flags"):
                assert response["new_flags"] == [square] and not response["newly_opened"]
            if square is None and response and response.get("new_flags"):
                assert len(response["new_flags"]) == 1 and not response["newly_opened"]
            moves.append(item)
        return actual, moves, [packet["frame"] for packet in packets]


def study_headings():
    references = []
    for folder, outcome, printed in (
        ("calibration", "win", "YOU WIN!"),
        ("fresh", "loss", "BOOM! Game Over!"),
    ):
        witness = json.loads((HERE / folder / "witness.json").read_bytes())
        data = (HERE / folder / witness["image"]).read_bytes()
        assert witness["transcription"] == printed and sha256(data).hexdigest() == witness["sha256"]
        references.append((outcome, letters(rgb(data), witness["board_top"])))
    return references


def compare_pair(case, captures, ids, readers, cases, *, additional_headings=()):
    viewport, date, salt = cases[case]
    players, streams, moves = {}, {}, {}
    extra = [*study_headings(), *additional_headings]
    for role in ("release", "trial"):
        folder = captures / case / role
        score, stream = check(folder, ids[role]["notebook"], readers, extra_headings=extra)
        practice, log, frames = score_actions(folder, score)
        assert frames == sorted(set(frames))
        score["missing_scheduled_frames"] = sorted(set(range(4, 1200, 4)) - set(frames))
        assert (practice["practice_date"], practice["practice_seed_salt"]) == (date, salt)
        assert score["viewport"] == viewport
        counts = dict(placed_on_board=0, received_with_hint=0)
        for move in log:
            if (move["response"] or {}).get("new_flags"):
                key = "received_with_hint" if move["square"] is None else "placed_on_board"
                counts[key] += 1
        score.update(counts)
        players[role], streams[role], moves[role] = score, dict(zip(frames, stream, strict=True)), log
    old,new=players["release"],players["trial"]
    assert old["seed"] == new["seed"] and old["opening"] == new["opening"]
    left, right = streams["release"], streams["trial"]
    shared = sorted(left.keys() & right.keys())
    matched_controls = sum(left[f][:2] == right[f][:2] for f in shared)
    matched_pictures = sum(left[f][2:] == right[f][2:] for f in shared)
    first = next((f for f in sorted(left.keys() | right.keys())
                  if f not in left or f not in right or left[f][:2] != right[f][:2]), None)
    valid = all(r["clean"] and r["unknown_pictures"] == 0 and r["all_clicks_acknowledged"]
                and "unrecognized" not in r["headings"] for r in players.values())
    if case == "b":
        passed = old["headings"].get("loss") == 27.1 and new["win"] and new["final_open"] == 80 and new["flags"]==20
    elif case in ("a","c"):
        passed = old["win"] and new["win"]
    else:
        passed = new["final_open"] >= old["final_open"] and ("loss" not in new["headings"] or "loss" in old["headings"]) and (not old["win"] or new["win"])
    return dict(players=players, matching_controls=matched_controls, matching_pictures=matched_pictures,
                shared_slots=len(shared), first_changed_decision=first//4 if first is not None else None, passes=bool(valid and passed)), moves


def evaluate(captures, release, trial, *, requested):
    ids = json.loads((HERE/"builds.json").read_bytes())
    readers={}
    for role, source in (("release", release), ("trial", trial)):
        assert sha256(source.read_bytes()).hexdigest() == ids[role]["module"]
        if "fonts" in ids[role]:
            fonts = source.with_name("numbered_tile_fonts.py")
            assert sha256(fonts.read_bytes()).hexdigest() == ids[role]["fonts"]
            load_reader(fonts, "numbered_tile_fonts")
        readers[role]=load_reader(source,"flag_balance_check_"+role)
    _, cases, _, _, _ = settings(HERE)
    boards, moves = {}, {}
    for case in requested:
        boards[case], moves[case] = compare_pair(case,captures,ids,readers,cases)
    if set(boards)==set(cases):
        seeds={k:v["players"]["trial"]["seed"] for k,v in boards.items()}
        assert seeds["a"]==seeds["c"] and len(set(seeds.values()))==4
    return dict(boards=boards, all_five_passed=set(boards)==set(cases) and all(v["passes"] for v in boards.values())), moves


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    for arg in ("captures","release_module","trial_module"):
        cli.add_argument(arg,type=Path)
    cli.add_argument("--cases",default="abcde")
    cli.add_argument("--moves",type=Path)
    a=cli.parse_args()
    scores,moves=evaluate(a.captures,a.release_module,a.trial_module,requested=a.cases)
    if a.moves:a.moves.write_text(json.dumps(moves,indent=2)+"\n")
    print(json.dumps(scores,indent=2))
