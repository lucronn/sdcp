"""Reconcile the registered games with the JPEGs, actions and organizer output."""
from hashlib import sha256
from io import BytesIO
from itertools import pairwise
import json
from pathlib import Path
import re
from runpy import run_path
import sys

HERE = Path(__file__).resolve().parent
PREVIOUS = run_path(str(HERE.parent / "verify.py"))
BASE = PREVIOUS["BASE"]
DAYS = {"november": "2026-11-11", "july": "2026-07-23"}
KNOWN_JULY = "b42863380381db81bebf305834f90134a6deb40f9471aa4644d244c0b5ed7438"
REFERENCES = {
    "november": {"installed": HERE.parents[1] / "mac/november-selected.tar.xz",
                 "three_move": HERE.parent / "three.tar.xz"},
    "july": {"installed": HERE.parents[5] / "maze-flower-on-battery-route/current-notebook/mac/2026-07-23-selected.tar.xz",
             "earlier_best": HERE.parents[4] / "july.tar.xz"},
}
WINDOWS = run_path(str(HERE / "play.py"))["WINDOWS"]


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


def pictured(grid, index, frame):
    row = grid[frame]
    board, hud = BASE["read_picture"](BytesIO(index[frame]))
    assert hud == row["hud"] and board == row["maze_tiles"]
    return dict(frame=frame, **hud, player=board.find("@"), action=row["key"])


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
    points = [pictured(grid, index, f) for f in range(frame,last+1,4)
              if f in index and grid[f].get("hud")]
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


def compare(label):
    day = DAYS[label]
    ident = read(HERE / "identity.json")
    job = read(HERE / (label + ".job.json"))
    assert (job["host"],job["label"],job["date"],job["exit"],job["notebook"]) == (
        "mac",label,day,0,ident["candidate"])
    assert job["start_ns"] < job["end_ns"]
    if label == "july":
        assert read(HERE / "november.job.json")["end_ns"] < job["start_ns"]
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
    ids = dict(installed=PREVIOUS["INSTALLED"], three_move=ident["parent"], earlier_best=KNOWN_JULY)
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
            score_difference=stats["peak"]["score"]-old["peak"]["score"], first_difference=difference,
            first_life_food_difference=PREVIOUS["food_difference"](previous_food,trial_food),
            opening_frames_from_trial=supplied)
    end = stats["first_life"]["depletion"]
    crossing = first_life_crossing(data,rows,end["frame"] if end else max(rows),14 if label=="november" else 50)
    target = 3692 if label == "november" else 4266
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
