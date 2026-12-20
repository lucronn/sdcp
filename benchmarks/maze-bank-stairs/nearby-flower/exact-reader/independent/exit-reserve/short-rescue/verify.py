"""Reconcile the registered games with the JPEGs, actions and organizer output."""
from hashlib import sha256
from io import BytesIO
from itertools import pairwise
import json
from pathlib import Path
import re
from runpy import run_path
from statistics import median, quantiles
import sys

HERE = Path(__file__).resolve().parent
PREVIOUS = run_path(str(HERE.parent / "verify.py"))
BASE = PREVIOUS["BASE"]
LAUNCHER = run_path(str(HERE / "play.py"))
DAYS = LAUNCHER["DAYS"]
KNOWN_JULY = "b42863380381db81bebf305834f90134a6deb40f9471aa4644d244c0b5ed7438"
REFERENCES = {
    "november": {"installed": HERE.parents[1] / "mac/november-selected.tar.xz",
                 "three_move": HERE.parent / "three.tar.xz"},
    "july": {"installed": HERE.parents[5] / "maze-flower-on-battery-route/current-notebook/mac/2026-07-23-selected.tar.xz",
             "earlier_best": HERE.parents[4] / "july.tar.xz"},
    "june": {"installed": HERE.parents[1] / "mac/june-selected.tar.xz",
             "earlier_filter": HERE.parents[1] / "mac/june-trial.tar.xz"},
}
WINDOWS = LAUNCHER["WINDOWS"]


def read(path):
    return json.loads(path.read_bytes())


def junctions(files, grid, label):
    index = {}
    for entry in map(json.loads, files["junction.jsonl"].splitlines()):
        frame, digest = entry["frame"], entry["sha256"]
        assert frame not in index and frame in grid
        pic = files["junction/" + digest + ".jpg"]
        assert sha256(pic).hexdigest() == grid[frame]["image_sha256"] == digest
        index[frame] = pic
    assert sorted(index) == list(index)
    assert all(f in index for start, end in WINDOWS[label] for f in grid if start <= f <= end)
    return index


def pictured(grid, index, frame, *, check_all_tiles=True):
    row = grid[frame]
    board, hud = BASE["read_picture"](BytesIO(index[frame]))
    recorded = row["maze_tiles"]
    assert hud == row["hud"] and len(board) == len(recorded) == 600
    differences = [dict(tile=i, picture=a, ledger=b) for i,(a,b) in enumerate(zip(board,recorded)) if a != b]
    if check_all_tiles:
        assert not differences
    else:
        # A settled wall mask and a single-frame reading can differ. Rewards, stairs
        # and the player must agree everywhere for the pickup and movement evidence.
        assert all({d["picture"],d["ledger"]} == {"#","."} for d in differences)
    point = dict(frame=frame, **hud, player=board.index("@"), action=row["key"])
    if differences:
        point["terrain_differences"] = differences
    return point


def check_probe(case, grid, index, last):
    frame = case["frame"]
    if frame not in grid:
        return dict(frame=frame, delivered=False)
    row = grid[frame]
    point = pictured(grid, index, frame)
    matched = case["picture"] == row["image_sha256"]
    result = dict(frame=frame, registered_picture=matched, expected=case["actual"],
                  actual=row["key"], picture=row["image_sha256"], initial=point,
                  acknowledged=frame+4 in grid and BASE["receipt"](grid[frame+4], row))
    if not matched:
        return result
    points = [pictured(grid, index, f, check_all_tiles=(f==frame)) for f in range(frame,last+1,4)
              if f in index and grid[f].get("hud")]
    differences = []
    for point in points:
        for d in point.pop("terrain_differences",[]):
            crossed = any(p["floor"] == point["floor"] and p["player"] == d["tile"] for p in points)
            differences.append(dict(frame=point["frame"],**d,on_observed_player_path=crossed))
    unsettled = {(d["frame"],d["tile"]) for d in differences}
    for d in differences:
        frame, tile = d["frame"],d["tile"]
        floor = grid[frame]["hud"]["floor"]
        same_room = [p["frame"] for p in points if p["floor"] == floor and (p["frame"],tile) not in unsettled]
        before = next((f for f in reversed(same_room) if f < frame),None)
        after = next((f for f in same_room if f > frame),None)
        if before is not None and after is not None:
            d["flanking_pictures"] = {str(f):grid[f]["maze_tiles"][tile] for f in (before,after)}
    result["terrain_differences"] = differences
    events = {}
    for a, b in pairwise(points):
        for name, changed in (("first_food", b["nutrients"] > a["nutrients"]),
                              ("first_charge_gain", b["battery"] > a["battery"]),
                              ("next_floor", b["floor"] > a["floor"])):
            if changed and name not in events:
                arrows = [f for f in grid if frame <= f < b["frame"] and
                          grid[f]["tool"] == "press_key" and (grid[f]["key"] or "").startswith("Arrow")]
                accepted = sum(f+4 in grid and BASE["receipt"](grid[f+4],grid[f]) for f in arrows)
                events[name] = dict(before=a, after=b, game_seconds=round((b["frame"]-frame)/20,2),
                                    arrows=len(arrows), acknowledged_arrows=accepted,
                                    lowest_charge_before=min(p["battery"] for p in points if p["frame"]<b["frame"]))
    result.update(events)
    return result


def first_life_crossing(data, rows, end_frame, floor):
    event = next((e for e in data["floor_transitions"]
                  if (e["old_floor"],e["new_floor"]) == (floor-1,floor) and
                  e["first_new_frame"] <= end_frame), None)
    if event is None:
        return None
    frame = next(f for f, r in rows.items() if event["first_new_frame"] <= f <= end_frame
                 and (r.get("hud") or {}).get("floor") == floor)
    return dict(frame=frame, **rows[frame]["hud"])


def changed_picture_timing(reference, trial):
    times = []
    previous_image = None
    for frame in range(4,12000,4):
        a,b = reference.get(frame),trial.get(frame)
        if not a or not b or a["image_sha256"] != b["image_sha256"] or BASE["choice"](a) != BASE["choice"](b):
            break
        if previous_image is not None and b["image_sha256"] != previous_image:
            times.append((a["relay_ms"],b["relay_ms"]))
        previous_image = b["image_sha256"]
    if not times:
        return dict(matched_changes=0)
    def distribution(values):
        p95 = quantiles(values,n=100,method="inclusive")[94] if len(values)>1 else values[0]
        return dict(median_ms=round(median(values),3),p95_ms=round(p95,3))
    reference_ms, trial_ms = zip(*times)
    return dict(matched_changes=len(times), reference=distribution(reference_ms), trial=distribution(trial_ms),
                median_paired_difference_ms=round(median(b-a for a,b in times),3))


def later_alignment(reference, trial, fork):
    best = None
    length = 0
    next_room = None
    floor = trial[fork]["hud"]["floor"] + 1
    for f in range(fork+4,12000,4):
        a,b = reference.get(f),trial.get(f)
        same = bool(a and b and a["image_sha256"] == b["image_sha256"] and BASE["choice"](a) == BASE["choice"](b))
        length = length+1 if same else 0
        if length and (best is None or length > best["turns"]):
            best = dict(first_frame=f-4*(length-1),last_frame=f,turns=length)
        if next_room is None and b and (b.get("hud") or {}).get("floor") == floor:
            next_room = dict(frame=f,hud=b["hud"],same_picture_and_action=same)
    return dict(next_floor=next_room,longest_matching_run=best)


def compare(label):
    day = DAYS[label]
    ident = read(HERE / "identity.json")
    job = read(HERE / (label + ".job.json"))
    assert (job["host"],job["label"],job["date"],job["exit"],job["notebook"]) == (
        "mac",label,day,0,ident["candidate"])
    assert job["start_ns"] < job["end_ns"]
    if label == "july":
        assert read(HERE / "november.job.json")["end_ns"] < job["start_ns"]
    if label == "june":
        assert read(HERE / "mac/profiled.job.json")["end_ns"] < job["start_ns"]
    files = BASE["load_archive"](HERE / (label + ".tar.xz"))
    stats, data, rows = PREVIOUS["summary"](files, ident["candidate"], day)
    assert data["source_sha256"] == ident["agent_sha256"]
    index = junctions(files, rows, label)
    probes = []
    for case in read(HERE / "cases.json"):
        if case["day"] == day:
            end = next(e for s,e in WINDOWS[label] if s <= case["frame"] <= e)
            probes.append(check_probe(case, rows, index, end))
    references = {}
    ids = dict(installed=PREVIOUS["INSTALLED"], three_move=ident["parent"],
               earlier_best=KNOWN_JULY, earlier_filter=PREVIOUS["PARENT"])
    for name,path in REFERENCES[label].items():
        archive = BASE["load_archive"](path)
        opening = json.loads(archive["practice.json"])["opening_layout"]
        # Two July controls retained opening hashes. Supply the bytes recorded by the new run
        # only when the control's own opening ledger and per-frame SHA both authenticate them.
        supplied = []
        for f,h in zip(opening["frames"],opening["images"],strict=True):
            key = f"opening/{f:05}.jpg"
            if key not in archive:
                assert sha256(files[key]).hexdigest() == h
                archive[key] = files[key]
                supplied.append(f)
        old, control, prior = PREVIOUS["summary"](archive, ids[name], day)
        assert control["seed"] == data["seed"] and opening["walls"] == data["opening_layout"]["walls"]
        difference = PREVIOUS["first_difference"](prior,rows)
        if difference and difference.get("same_picture") and difference["frame"] in index:
            f = difference["frame"]
            difference["pictured"] = pictured(rows,index,f)
            difference["acknowledged"] = f+4 in rows and BASE["receipt"](rows[f+4],rows[f])
        same = sum(prior[f]["image_sha256"] == rows[f]["image_sha256"] and
                   BASE["choice"](prior[f]) == BASE["choice"](rows[f]) for f in prior.keys() & rows.keys())
        previous_food = PREVIOUS["first_life_food"](prior,old["first_life"]["depletion"])
        trial_food = PREVIOUS["first_life_food"](rows,stats["first_life"]["depletion"])
        references[name] = dict(notebook=ids[name], peak=old["peak"], first_life_peak=old["first_life"]["peak"],
            turns=old["turns"], clean=old["clean"], matching_pictures_and_actions=same,
            changed_picture_round_trip=changed_picture_timing(prior,rows),
            score_difference=stats["peak"]["score"]-old["peak"]["score"], first_difference=difference,
            first_life_food_difference=PREVIOUS["food_difference"](previous_food,trial_food),
            opening_frames_from_trial=supplied)
        if label == "june" and name == "installed" and difference and difference.get("same_picture"):
            references[name]["after_fork"] = later_alignment(prior,rows,difference["frame"])
    end = stats["first_life"]["depletion"]
    floor = {"november":14, "july":50, "june":28}[label]
    crossing = first_life_crossing(data,rows,end["frame"] if end else max(rows),floor)
    target = {"november":3692, "july":4266, "june":9828}[label]
    passed = stats["clean"] and stats["peak"]["score"] >= target and (label != "july" or crossing is not None)
    return dict(date=day, notebook=ident["candidate"], seed=data["seed"], target=target,
                result=stats, first_life_crossing=crossing, junctions=probes, controls=references, passed=passed)


def linux():
    tools = run_path(str(HERE.parent / "check_circuits.py"))["CHECKS"]
    ident = read(HERE / "identity.json")
    assert read(HERE.parent / "three/linux/ordinary.job.json")["exit"] == 0
    baseline, _, _ = tools["measured"](HERE.parent / "three/linux","ordinary",ident["parent"])
    job = read(HERE / "linux/ordinary.job.json")
    assert job["exit"] == 0 and job["end_ns"] > job["start_ns"]
    result, _ = tools["ordinary_mode"](HERE / "linux","ordinary",
                dict(candidate=ident["candidate"],candidate_agent=ident["agent_sha256"]),baseline)
    return result


def builds():
    ident = read(HERE / "identity.json")
    expected_helpers = {"change_grid_v1.so","clear_search_v1.so","jpeg_rows_v1.so",
                        "mask_windows_v1.so","merge_board_v1.so","race_resize_v1.so"}
    checked = {}
    for host in ("mac","linux"):
        report = read(HERE / (host+"-checks.json"))
        assert report["host"] == host and report["active"] == PREVIOUS["INSTALLED"]
        assert all(report[k] == value for k,value in ident.items())
        assert report["builder_matches"] and set(report["native"]) == expected_helpers
        log = (HERE / (host+"-suite.txt")).read_text()
        counts = re.findall(r"^Ran (\d+) tests? in ",log,re.MULTILINE)
        assert counts == [str(report["tests"])] and re.search(r"^OK$",log,re.MULTILINE)
        checked[host] = dict(tests=report["tests"],helpers=report["native"],notebook=report["candidate"])
    return checked


def cross_games():
    old = run_path(str(HERE.parent / "check_circuits.py"))["CHECKS"]
    ident = read(HERE / "identity.json")
    ids = dict(candidate=ident["candidate"], candidate_agent=ident["agent_sha256"])
    hosts = {}
    for host in ("mac","linux"):
        baseline, _ = old["circuit"](old["ROTATION"]/(host+"-trial.tar.xz"),PREVIOUS["INSTALLED"])
        folder = HERE / host
        prior_end = read(HERE / "july.job.json")["end_ns"] if host == "mac" else 0
        modes = {}
        for tag in ("ordinary","profiled"):
            job = read(folder / (tag+".job.json"))
            assert job["exit"] == 0 and prior_end < job["start_ns"] < job["end_ns"]
            prior_end = job["end_ns"]
            measured, _ = old["ordinary_mode"](folder,tag,ids,baseline)
            modes[tag] = measured
        hosts[host] = modes
    return hosts


if __name__ == "__main__":
    label = sys.argv[1]
    if label in DAYS:
        result = compare(label)
    else:
        result = {"linux":linux, "builds":builds, "cross-games":cross_games}[label]()
    print(json.dumps(result,indent=2))
