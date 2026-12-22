"""Read every original decision picture, receipt and saved organizer score."""

import argparse
import gzip
from hashlib import sha256
import json
from pathlib import Path
import sys

import polars as pl

HERE = Path(__file__).resolve().parent
IDENTITY = json.loads((HERE / "identity.json").read_bytes())
CASES = json.loads((HERE / "cases.json").read_bytes())
GAME = "asteroid_capitalist"
DATE = "2026-07-23"
SALT = "pictured-flight-second-departure"


def read(path):
    return json.loads(path.read_bytes())


def lines(data):
    return list(map(json.loads, data.splitlines()))


def assess(folder, pictures, case, notebook):
    from practice_hud import confirmed_flight_earnings, pictured_panel, read_flight_menu, read_panel

    episode = read(folder / "practice.json")
    record, = read(folder / "gga_run_details.json")["per_game_results"]
    saved, = pl.read_parquet(folder / "submission.parquet").to_dicts()
    packets = read(folder / "pictures.json")
    turns = lines((folder / "turns.jsonl").read_bytes())
    header = packets[0]["info"]
    assert not {"title", "genre", "game_id"}.intersection(header)
    assert all(header[k] == v for k, v in CASES[case].items())
    assert (header["width"], header["height"], header["fps"]) == (1600, 1000, 20)
    assert episode["game"] == record["game_id"] == saved["game_id"] == GAME
    assert episode["practice_date"] == DATE and episode.get("practice_seed_salt") == (SALT if case == "B" else None)
    assert episode["notebook_sha256"] == notebook and episode["seed"] == record["seed"]
    assert saved == episode["gateway_row"] and saved["score"] == record["normalized_score"]
    assert len(turns) == episode["steps"] == record["cadence_stats"]["replies"]
    clean = ([row["frame"] for row in turns] == list(range(4, 600, 4))
             and episode["game_s"] == 30 and record["status"] == "ok" and not episode["wall_capped_s"]
             and not any(episode[k] for k in ("agent_errors", "refused", "dropped"))
             and not record["action_errors"] and not any(record["cadence_stats"][k]
                 for k in ("replaced", "refused", "dropped", "reloads", "relaunches")))
    previous = None
    readings = []
    seen = set()
    for turn, packet in zip(turns, packets, strict=True):
        tick = turn["frame"]
        assert (packet["frame"], packet["image"]) == (tick, turn["image_sha256"])
        assert packet["recent"][-1] == [tick / 20, packet["image"]]
        for index, (t, key) in enumerate(packet["recent"]):
            assert t == (tick - 3 + index) / 20 and len(key) == 64
            if key not in seen:
                assert sha256((pictures / (key + ".jpg")).read_bytes()).hexdigest() == key
                seen.add(key)
        jpeg = (pictures / (packet["image"] + ".jpg")).read_bytes()
        visual = read_panel(pictured_panel(jpeg)) or read_flight_menu(jpeg)
        assert all(visual.get(k) == turn.get(k) for k in ("cash", "ships", "menu", "result_cash",
                                                           "cash_candidates", "cash_prefix_candidates"))
        readings.append(dict(visual, seconds=tick / 20, frame=tick))
        if previous:
            ack = turn["previous"]
            clean = clean and ack.get("ok") is True and ack["tool"] == previous["tool"]
            clean = clean and previous["frame"] < ack["run_frame"] <= ack["received_frame"] <= tick
            clean = clean and not any(ack.get(k) for k in ("dropped", "replaced", "error", "notice"))
        previous = turn
    confirmed = confirmed_flight_earnings(readings)
    assert confirmed == episode["flight_earnings"]
    value = confirmed["confirmed_dollars"]
    assert value == episode["practice_score"]["value"]
    held_primary = sum(any("left" in step.get("buttons", []) for step in row["params"].get("steps", []))
                       for row in turns)
    menu_pictures = None
    if all(row.get("menu") is True for row in readings):
        openings = {key for key in seen if read_flight_menu((pictures / (key + ".jpg")).read_bytes()).get("menu")}
        menu_pictures = sum(key in openings for packet in packets for _, key in packet["recent"])
    summary = dict(seed=episode["seed"], dollars=value, turns=len(turns), clean=bool(clean),
                   held_primary_sequences=held_primary, all_menu_picture_count=menu_pictures,
                   raw_organizer_score=record["score"], saved_score=saved["score"],
                   corroborated_lives=confirmed["legs"], last_visible_ships=next(
                       (r["ships"] for r in reversed(readings) if r.get("ships") is not None), None))
    return summary, turns


def compare(a, b):
    pairs = list(zip(a, b))
    controls = [(x["frame"], x["tool"], x["params"]) == (y["frame"], y["tool"], y["params"])
                for x, y in pairs]
    pictures = [x["frame"] == y["frame"] and x["image_sha256"] == y["image_sha256"] for x, y in pairs]
    return dict(matching_controls=sum(controls), matching_pictures=sum(pictures),
                first_different_control=next((x["seconds"] for (x, _), equal in zip(pairs, controls) if not equal), None),
                first_different_picture=next((x["seconds"] for (x, _), equal in zip(pairs, pictures) if not equal), None))


def study(root):
    names = [("original-release", "original", "prior"), ("A-release", "A", "prior"),
             ("A-trial", "A", "trial"), ("B-release", "B", "prior"), ("B-trial", "B", "trial")]
    for name, role in (("linux-B-release", "prior"), ("linux-B-trial", "trial"), ("package-B", "trial")):
        if (root / name).is_dir():
            names.append((name, "B", role))
    results, moves = {}, {}
    for name, case, role in names:
        results[name], moves[name] = assess(root / name, root / "pictures", case, IDENTITY[role])
    baseline = HERE.parent / "pictured-minefield/pennant-portability/stock/asteroid_capitalist/turns.jsonl.gz"
    pairs = {"named_to_original": compare(lines(gzip.decompress(baseline.read_bytes())), moves["original-release"]),
             "original_to_A_trial": compare(moves["original-release"], moves["A-trial"])}
    for label in ("A", "B", "linux-B"):
        if label + "-trial" not in moves:
            continue
        first, second = (label + suffix for suffix in ("-release", "-trial"))
        assert results[first]["seed"] == results[second]["seed"]
        a, b = (results[n] for n in (first, second))
        gain = None if a["dollars"] is None or b["dollars"] is None else b["dollars"] - a["dollars"]
        pairs[label] = dict(compare(moves[first], moves[second]), gain=gain,
                            qualified=None if gain is None else a["clean"] and b["clean"] and gain >= 100)
    if "package-B" in moves:
        pairs["package"] = compare(moves["B-trial"], moves["package-B"])
    return dict(runs=results, pairs=pairs)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("root", type=Path)
    p.add_argument("source", type=Path, help="Unpacked practice source")
    p.add_argument("--write", action="store_true")
    args = p.parse_args()
    sys.path.insert(0, str(args.source.resolve()))
    result = study(args.root)
    if args.write:
        (HERE / "results.json").write_text(json.dumps(result, indent=2) + "\n")
    else:
        assert result == read(HERE / "results.json")
    print(json.dumps(result["pairs"], indent=2))
