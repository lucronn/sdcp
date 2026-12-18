"""Recalculate counterfactual routes, actual battery pickups and dated maze scores."""
from hashlib import sha256
from copy import deepcopy
import gzip
import json
from pathlib import Path
import shutil
import sys

from route_oracle import alternatives, choice, neighbors

HERE = Path(__file__).resolve().parent
DAYS = {"march": "2026-03-11", "june": "2026-06-21"}
schedule = list(range(4, 2400, 4))


def packed(path):
    return json.loads(gzip.decompress(path.read_bytes()))


def history():
    records = json.loads((HERE / "historical-decisions.json").read_text())
    result = {}
    for day in ("2026-03-11", "2026-03-12"):
        report = records[day]
        file = HERE.parent / "fresh-maze" / day / "selected/turns.jsonl.gz"
        assert sha256(file.read_bytes()).hexdigest() == report["ledger_sha256"]
        cases = []
        changed = []
        for t in map(json.loads, gzip.decompress(file.read_bytes()).splitlines()):
            board, hud = t.get("observed_board") or "", t.get("observed_counters") or {}
            key = t["params"].get("key")
            if (board.count("@") != 1 or board.count(">") != 1 or hud.get("score") != hud.get("floor", -1)*hud.get("nutrients", -1)
                    or not 1 <= hud.get("battery", 0) <= 44):
                continue
            options = alternatives(board, hud, key)
            if options:
                selected = choice(options)
                cases.append(dict(frame=t["frame"], picture=t["image_sha256"], original=key, trial=selected["key"], hud=hud))
                if key != selected["key"]:
                    changed.append(dict(frame=t["frame"], original=options[0], trial=selected))
        assert cases == report["cases"]
        result[day] = dict(opportunities=len(cases), changed=changed)
    return result


def clean(prior, tool, frame):
    return (prior.get("frame") == frame and prior.get("ok") is True and prior.get("tool") == tool
            and not any(prior.get(k) for k in ("error", "dropped", "replaced", "notice")))


def terrain_changes(earlier, later):
    return [i for i, (a, b) in enumerate(zip(earlier, later, strict=True))
            if (a == "#", a == ">") != (b == "#", b == ">")]


def actual_pickup(rows, index, selected):
    start = rows[index]
    base, board = start["hud"], start["maze_tiles"]
    position, dest = board.index("@"), selected["dest"]
    assert board[dest] == "b"
    for j in range(index + 1, min(len(rows), index + 7)):
        prev, current = rows[j-1], rows[j]
        if current["frame"] != prev["frame"] + 4 or not clean(current["previous"], prev["tool"], current["frame"]):
            return None
        if j == index + 1:
            ack = current["previous"]
            if not (type(ack.get("run_frame")) is type(ack.get("received_frame")) is int
                    and start["frame"] <= ack["run_frame"] <= ack["received_frame"] <= current["frame"]):
                return None
        cells, hud = current["maze_tiles"], current["hud"]
        if (not cells or not hud or hud["floor"] != base["floor"] or hud["nutrients"] != base["nutrients"]
                or hud["score"] != base["score"] or hud["battery"] not in (base["battery"], base["battery"] + 5)):
            return None
        if terrain_changes(board, cells):
            return None
        if cells.index("@") == dest and hud["battery"] == base["battery"] + 5:
            return current["frame"]
        if cells.index("@") not in (position, dest) or current["tool"] != "skip":
            return None
    return None


def reject_broken_pickups(rows, reported):
    first = next((c for c in reported if c["arrival"] is not None), None)
    if first is None:
        return
    snippet = [r for r in rows if first["frame"] <= r["frame"] <= first["arrival"]]
    target = dict(neighbors(snippet[0]["maze_tiles"].index("@")))[first["battery_move"]]
    for defect in ("gap", "receipt", "charge", "floor"):
        bad = deepcopy(snippet)
        if defect == "gap":
            bad[1]["frame"] += 4
        elif defect == "receipt":
            bad[1]["previous"]["ok"] = False
        elif defect == "charge":
            bad[-1]["hud"]["battery"] = first["start_charge"]
        else:
            bad[-1]["hud"]["floor"] += 1
        assert actual_pickup(bad, 0, {"dest": target}) is None


def game(data, identity, label, date):
    r, rows = data["receipt"], data["decisions"]
    assert r["notebook_sha256"] == identity[label] and r["source_sha256"] == identity[label + "_source"]
    assert r["practice_date"] == r["opening_layout"]["pictured_date"] == date and r["game_s"] == 120
    assert r["gateway_row"] == data["parquet"][0] and len(data["parquet"]) == 1
    frames = [t["frame"] for t in rows]
    assert frames == sorted(set(frames)) and set(frames) <= set(schedule) and len(frames) == r["steps"]
    assert all(t["seconds"] == t["frame"] / 20 and t["grid_frames"] == 4 and len(t["image_sha256"]) == 64 for t in rows)
    ack_problems = [b["frame"] for a, b in zip(rows, rows[1:]) if not clean(b["previous"], a["tool"], b["frame"])]
    peak = r["practice_score"]["picture"]
    by_frame = {t["frame"]: t for t in rows}
    peak_turn = by_frame[peak["frame"]]
    assert peak["sha256"] == peak_turn["image_sha256"] and all(peak[k] == peak_turn["hud"][k] for k in peak_turn["hud"])
    scores = [h["score"] for t in rows if (h := t["hud"]) and h["score"] == h["floor"] * h["nutrients"]]
    assert max(scores) == peak["score"] == r["practice_score"]["value"]
    changed = []
    indices = {r["frame"]: i for i, r in enumerate(rows)}
    callback_frames = [c["frame"] for c in data["choices"]]
    assert callback_frames == sorted(set(callback_frames))
    for c in data["choices"]:
        i = indices[c["frame"]]
        t = rows[i]
        board = t["maze_tiles"]
        assert board and (t["seconds"], t["hud"], board.index("@"), board.index(">")) == (c["seconds"], c["hud"], c["player"], c["stairs"])
        options = alternatives(board, t["hud"], c["original"])
        selected = choice(options)
        assert selected["key"] == c["trial"] != c["original"]
        sent = t["tool"] == "press_key" and t["params"].get("key") == c["trial"]
        arrival = actual_pickup(rows, i, selected) if sent else None
        inconsistent = None
        if sent and arrival is None:
            for later in rows[i+1:i+7]:
                cells, h = later["maze_tiles"], later["hud"]
                if cells and h and cells[selected["dest"]] == "@" and h == dict(t["hud"], battery=t["hud"]["battery"] + 5):
                    changed_tiles = terrain_changes(board, cells)
                    if changed_tiles:
                        inconsistent = dict(frame=later["frame"], changed_tiles=changed_tiles, charge=h["battery"])
                        recovered = next((r for r in rows[i+1:i+9] if r["frame"] > later["frame"] and r["maze_tiles"]
                                          and r["hud"]["floor"] == h["floor"] and all(
                                              r["maze_tiles"][j] == board[j] for j in changed_tiles)), None)
                        inconsistent["restored_frame"] = recovered["frame"] if recovered else None
                    break
        changed.append(dict(frame=t["frame"], empty_move=c["original"], battery_move=c["trial"],
                            predicted_exit=[options[0]["exit_charge"], selected["exit_charge"]],
                            predicted_steps=[options[0]["remaining_steps"], selected["remaining_steps"]],
                            floor=c["hud"]["floor"], start_charge=c["hud"]["battery"], sent=sent, arrival=arrival,
                            inconsistent_terrain=inconsistent))
    reject_broken_pickups(rows, changed)
    missing = sorted(set(schedule) - set(frames))
    health = not (missing or ack_problems or any(r[k] for k in ("wall_capped_s", "agent_errors", "dropped", "refused")))
    return dict(steps=len(frames), missing=missing, ack_problems=ack_problems, health=health, peak=peak,
                gateway_score=r["gateway_row"]["score"], changes=changed)


def next_floor(rows, start):
    base = next(row for row in rows if row["frame"] == start)["hud"]
    if not base:
        return None
    for row in rows:
        h = row["hud"]
        if row["frame"] <= start or not h or not row["maze_tiles"] or h["score"] != h["floor"] * h["nutrients"]:
            continue
        if h["floor"] != base["floor"]:
            return dict(frame=row["frame"], seconds=row["seconds"], **h)
    return None


def compare(ordinary, trial):
    a, b = ordinary["decisions"], trial["decisions"]
    assert ordinary["receipt"]["seed"] == trial["receipt"]["seed"]
    assert ordinary["receipt"]["opening_layout"] == trial["receipt"]["opening_layout"]
    common = 0
    for old, new in zip(a, b):
        if (old["frame"], old["image_sha256"]) != (new["frame"], new["image_sha256"]):
            return dict(identical_prefix=common, first_matching_choice=None, divergence="picture or delivery")
        if (old["tool"], old["params"]) != (new["tool"], new["params"]):
            return dict(identical_prefix=common, first_matching_choice=old["frame"], divergence="control",
                        next_pictured_floor={k: next_floor(rows, old["frame"]) for k, rows in (("selected", a), ("trial", b))},
                        picture=old["image_sha256"], selected=[old["tool"], old["params"]], trial=[new["tool"], new["params"]])
        common += 1
    return dict(identical_prefix=common, first_matching_choice=None, divergence="none" if len(a) == len(b) else "delivery")


def evaluate():
    identity = json.loads((HERE / "identity.json").read_text())
    summary = dict(history=history(), pairs={})
    photos = []
    for month, date in DAYS.items():
        data = {label: packed(HERE/(month + "-" + label + ".json.gz")) for label in ("selected", "trial")}
        runs = {label: game(d, identity, label, date) for label, d in data.items()}
        first = compare(data["selected"], data["trial"])
        first_pickup = next((c for c in runs["trial"]["changes"]
                             if c["frame"] == first["first_matching_choice"] and c["arrival"] is not None), None)
        if first_pickup and any(t["frame"] == first_pickup["arrival"] for t in data["selected"]["decisions"]):
            photos.append((month + "-selected", first_pickup["arrival"], "original-after"))
        for label, run in runs.items():
            key = month + "-" + label
            photos.append((key, run["peak"]["frame"], "peak"))
            pickup = next((c for c in run["changes"] if c["arrival"] is not None), None)
            if pickup:
                photos.extend((key, frame, role) for frame, role in [(pickup["frame"], "issued"),
                              (pickup["frame"]+4, "acknowledged"), (pickup["arrival"], "arrived")])
            if first["first_matching_choice"] is not None:
                photos.append((key, first["first_matching_choice"], "first-control"))
            disagreement = next((c for c in run["changes"] if c["inconsistent_terrain"]), None)
            if disagreement:
                photos.extend([(key, disagreement["frame"], "terrain-before"),
                               (key, disagreement["inconsistent_terrain"]["frame"], "terrain-after")])
                if disagreement["inconsistent_terrain"]["restored_frame"]:
                    photos.append((key, disagreement["inconsistent_terrain"]["restored_frame"], "terrain-restored"))
        summary["pairs"][month] = dict(date=date, **runs, comparison=first)
    pairs = list(summary["pairs"].values())
    totals = {label: sum(p[label]["peak"]["score"] for p in pairs) for label in ("selected", "trial")}
    gain = totals["trial"] / totals["selected"] - 1
    pickups = sum(c["arrival"] is not None for p in pairs for c in p["trial"]["changes"])
    eligible = (gain >= .05 and all(p["trial"]["peak"]["score"] >= p["selected"]["peak"]["score"] for p in pairs)
                and all(p[k]["health"] for p in pairs for k in totals) and pickups > 0)
    summary.update(score_totals=totals, gain=gain, confirmed_redirected_pickups=pickups, eligible_for_circuit=eligible)
    return summary, photos


def pictures(wanted, working=None):
    sys.path.insert(0, str(HERE.parent / "maze-exits"))
    from maze_pixels import read_picture
    files = HERE / "pictures"
    digests = set()
    for name, frame, role in wanted:
        data = packed(HERE / (name + ".json.gz"))
        turn = next(t for t in data["decisions"] if t["frame"] == frame)
        digest = turn["image_sha256"]
        dest = files / (digest + ".jpg")
        if working is not None and not dest.exists():
            source = working/name/"pickup-pictures"/dest.name
            if role == "peak":
                source = working/name/data["receipt"]["practice_score"]["picture"]["image"]
            files.mkdir(exist_ok=True)
            shutil.copyfile(source, dest)
        assert sha256(dest.read_bytes()).hexdigest() == digest
        board, hud = read_picture(dest)
        assert hud == turn["hud"] and (turn["maze_tiles"] is None or board == turn["maze_tiles"])
        digests.add(digest)
    assert {p.stem for p in files.glob("*.jpg")} == digests


def verify_circuit(host, identity):
    circuit = packed(HERE / (host + "-circuit.json.gz"))
    assert (circuit["notebook"], circuit["agent"]) == (identity["trial"], identity["trial_source"])
    assert list(circuit["games"]) == ["off_line", "blarglike", "cavebots", "asteroid_capitalist"]
    result = {}
    for name, game_data in circuit["games"].items():
        r, rows = game_data["receipt"], game_data["turns"]
        assert r["game"] == name and r["gateway_row"] in circuit["parquet"] and r["game_s"] == 30
        assert r["steps"] == len(rows) and not any(r[k] for k in ("wall_capped_s", "agent_errors", "dropped", "refused"))
        frames = [t["frame"] for t in rows]
        grid = set(range(4, 600, 4))
        assert frames == sorted(set(frames)) and set(frames) <= grid
        assert all(clean(b["previous"], a["action"][0], b["frame"]) for a, b in zip(rows, rows[1:]))
        assert all(len(t["sha256"]) == 64 and 0 < t["wall_ns"] <= round(t["relay_ms"]*1e6)+500 for t in rows)
        missing = sorted(grid - set(frames))
        assert missing == game_data["missing"]
        result[name] = dict(received=len(rows), missing=missing)
    return result


if __name__ == "__main__":
    result, wanted = evaluate()
    identity = json.loads((HERE / "identity.json").read_text())
    result["circuits"] = {host: verify_circuit(host, identity) for host in ("linux", "mac")
                          if (HERE / (host + "-circuit.json.gz")).exists()}
    selection = json.loads((HERE / "selection.json").read_text())
    if not result["eligible_for_circuit"]:
        for host in ("mac", "linux"):
            assert selection[host] == {"selected": identity["selected"], "staged": identity["trial"]}
    for host in ("mac", "linux"):
        f = HERE / (host + "-suite.json")
        if f.is_file():
            suite = json.loads(f.read_text())
            assert suite["source"] == identity["trial_source"] and suite["exit"] == 0
            assert suite["count"] > 0 and suite["tail"][-1] == "OK"
    args = sys.argv[1:]
    pictures(wanted, Path(args[1]) if args[:1] == ["--collect"] else None)
    if args[:1] == ["--collect"]:
        (HERE / "results.json").write_text(json.dumps(result, indent=2) + "\n")
    else:
        assert result == json.loads((HERE/"results.json").read_text())
        print("Verified four actual games, archived route choices and original pickup and score JPEGs.")
