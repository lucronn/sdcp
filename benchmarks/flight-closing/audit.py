"""Replay the flight scorer and check closing balances against subsequent game pictures."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys

import polars as pl

HERE = Path(__file__).resolve().parent
GAME = "asteroid_capitalist"


def read(path):
    return json.loads(path.read_bytes())


def photographed(folder, pictures):
    from practice_hud import pictured_panel, read_panel, read_flight_menu

    episode = read(folder / "practice.json")
    game, = read(folder / "gga_run_details.json")["per_game_results"]
    saved, = pl.read_parquet(folder / "submission.parquet").to_dicts()
    rows = list(map(json.loads, (folder / "turns.jsonl").read_bytes().splitlines()))
    packets = read(folder / "pictures.json")
    assert game["seed"] == episode["seed"] and episode["game"] == game["game_id"] == saved["game_id"] == GAME
    assert saved == episode["gateway_row"] and saved["score"] == game["normalized_score"]
    assert game["score"] == episode["raw_score"] and game["status"] == "ok" and not episode["wall_capped_s"]
    assert not any(episode[k] for k in ("agent_errors","refused","dropped"))
    assert not any(game["cadence_stats"][k] for k in ("dropped","refused","replaced","reloads","relaunches"))
    assert game["cadence_stats"]["replies"] == episode["steps"] == len(rows)
    assert [r["frame"] for r in rows] == list(range(4, round(episode["game_s"]*20), 4))
    seen = set()
    for i, (row, packet) in enumerate(zip(rows, packets, strict=True)):
        frame = row["frame"]
        assert row["seconds"] == packet["seconds"] == frame/20
        assert frame == packet["frame"] and row["image_sha256"] == packet["image"]
        assert len(packet["recent"]) == 4 and packet["recent"][-1] == [row["seconds"],packet["image"]]
        for j, (t,key) in enumerate(packet["recent"]):
            assert t == (frame-3+j)/20
            if key not in seen:
                assert sha256((pictures / (key+".jpg")).read_bytes()).hexdigest() == key
                seen.add(key)
        jpeg = (pictures/(packet["image"]+".jpg")).read_bytes()
        hud = read_panel(pictured_panel(jpeg)) or read_flight_menu(jpeg)
        for k in ("cash","ships","cash_candidates","cash_if_uncovered","cash_prefix_candidates","menu","result_cash"):
            assert hud.get(k)==row.get(k)
        if i:
            prior = rows[i-1]
            ack = row["previous"]
            assert ack["ok"] and ack["tool"]==prior["tool"] and prior["frame"]<ack["run_frame"]<=ack["received_frame"]<=frame
            assert not any(ack.get(k) for k in ("error","dropped","replaced","notice"))
    return episode, rows, packets


def later_readings(rows, i, amount):
    """Look for a second pair among the next five decision pictures in the same life."""
    origin = rows[i]
    witnesses = []
    for j, row in enumerate(rows[i+1:i+6],1):
        if row.get("menu") or row.get("ships") != origin["ships"] or row["frame"] != origin["frame"]+4*j:
            break
        witnesses.append([row["frame"], row.get("cash")])
    paired = [v for (_,u),(_,v) in zip(witnesses,witnesses[1:]) if u == v and isinstance(v,int)]
    if any(v < amount for v in paired):
        return "contradicted", witnesses
    if amount in paired:
        return "corroborated", witnesses
    return "unresolved", witnesses


def analyze(folder, pictures, source, observed_run):
    from practice_hud import confirmed_flight_earnings, pictured_panel, read_panel

    episode, rows, packets = photographed(folder, pictures)
    changes, single_frame = [], []
    for i, (row, packet) in enumerate(zip(rows, packets, strict=True)):
        ordinary = confirmed_flight_earnings(rows[:i+1])
        amount = row.get("cash")
        # This is also the scorer's first condition for consulting the two images.
        if (ordinary["confirmed_dollars"] is None or not isinstance(amount, int)
                or amount <= ordinary["legs"][-1]["confirmed_peak"]):
            revised = ordinary
        else:
            last = [(t,(pictures/(key+".jpg")).read_bytes()) for t,key in packet["recent"][-2:]]
            revised = confirmed_flight_earnings(rows[:i+1], closing_frames=last)
            penultimate = read_panel(pictured_panel(last[0][1]))
            if (isinstance(penultimate.get("cash"),int) and penultimate["cash"] < amount and
                    isinstance(row.get("ships"),int) and penultimate.get("ships") == row["ships"]):
                assert revised == ordinary
                single_frame.append([row["frame"], packet["recent"][-2][1], packet["image"]])
        if "closing_cash" in revised and i+1 < len(rows):
            proof = revised["closing_cash"]
            category, later = later_readings(rows,i,proof["cash"])
            changes.append(dict(frame=row["frame"], seconds=row["seconds"], previous=proof["previous_peak"],
                                cash=proof["cash"],pictures=[p["sha256"] for p in proof["pictures"]],
                                later=category, witnesses=later))
    actual = revised if observed_run else ordinary
    assert actual==episode["flight_earnings"] and actual["confirmed_dollars"] == episode["practice_score"]["value"]
    closing = revised.get("closing_cash")
    if observed_run and closing:
        for p in closing["pictures"]:
            assert sha256((folder/p["image"]).read_bytes()).hexdigest() == p["sha256"]
    summary = dict(seed=episode["seed"], salt=episode["practice_seed_salt"], notebook=episode["notebook_sha256"],
                   decisions=len(rows), camera_frames=4*len(rows), source=source,
                   prior=ordinary["confirmed_dollars"], revised=revised["confirmed_dollars"],
                   closing=closing, raw_score=episode["raw_score"], saved_score=episode["gateway_row"]["score"],
                   early_stops=dict(Counter(c["later"] for c in changes)),
                   one_picture_increases_left_unconfirmed=len(single_frame))
    return summary, changes, rows, packets, single_frame


def ordinary_cli(root, expected, reference):
    from practice_hud import confirmed_flight_earnings

    folder = root/"default-cli"
    run = read(folder/"practice.json")
    game, = read(folder/"gga_run_details.json")["per_game_results"]
    saved, = pl.read_parquet(folder/"submission.parquet").to_dicts()
    assert game["status"] == "ok" and game["seed"] == run["seed"] == expected["seed"]
    assert "frame_hashes" not in run and "practice_request_builder" not in run
    assert game["cadence_stats"]["replies"] == run["steps"] == 299 and run["wall_capped_s"] is None
    assert not any(game["cadence_stats"][k] for k in ("dropped","replaced","refused","relaunches","reloads"))
    assert not any(run[k] for k in ("agent_errors","dropped","refused"))
    assert run["notebook_sha256"] == expected["notebook"] and run["gateway_row"] == saved
    assert saved["game_id"] == GAME and saved["score"] == game["normalized_score"] == 0
    rows = list(map(json.loads,(folder/"turns.jsonl").read_bytes().splitlines()))
    assert len(rows) == 299 and "image_sha256" not in rows[-1]
    for row, original in zip(rows, reference, strict=True):
        for field in ("frame","seconds","tool","params","cash","ships"):
            assert row.get(field) == original.get(field)
    digest = expected["closing"]
    frames, photo_bytes = [], 0
    for photo in digest["pictures"]:
        jpeg = (folder/photo["image"]).read_bytes()
        assert sha256(jpeg).hexdigest() == photo["sha256"]
        frames.append((photo["seconds"],jpeg))
        photo_bytes += len(jpeg)
    baseline = confirmed_flight_earnings(rows)
    updated = confirmed_flight_earnings(rows, closing_frames=frames)
    assert updated == run["flight_earnings"] and updated["closing_cash"] == digest
    assert baseline["confirmed_dollars"] == 870 and updated["confirmed_dollars"] == run["practice_score"]["value"] == 910
    return dict(decisions=299, matching_movement_and_reads=299, closing_picture_bytes=photo_bytes,
                old=870, revised=910, full_camera_archive=False)


def run(archived, fresh):
    identity = read(HERE / "identity.json")["notebook"]
    reports, ledger, samples, unique = {}, {}, {}, {}
    single_frame = set()
    for label,root,is_new in (("archived", archived,False),("live", fresh,True)):
        for folder in sorted(path.parent for path in root.glob("*/pictures.json")):
            key = label+"/"+folder.name
            summary, changes, rows, packets, singles = analyze(folder,root/"pictures",label,is_new)
            single_frame.update(map(tuple,singles))
            reports[key], ledger[key] = summary, changes
            if is_new:
                assert summary["notebook"] == identity
                assert summary["salt"] == {"A":"final-bank-a","B":"final-bank-b","repeat":"crossing-court-b"}[folder.name]
            if key in ("archived/B-release","live/repeat"):
                samples[key]=(rows,packets)
            for c in changes:
                # Copies of a photographed event count only once. If the two paths later
                # diverge, keep all later outcomes associated with that particular picture pair.
                event = (c["frame"], *c["pictures"])
                unique.setdefault(event,set()).add(c["later"])
    assert len(reports)==13 and {k[5:] for k in reports if k.startswith("live/")}=={"repeat","A","B"}
    released, repeat = (samples[k] for k in ("archived/B-release","live/repeat"))
    a,b = (reports[k] for k in ("archived/B-release","live/repeat"))
    assert a["seed"]==b["seed"] and a["notebook"]==b["notebook"]==identity
    matched = sum((x["frame"],x["tool"],x["params"]) == (y["frame"],y["tool"],y["params"])
                  for x,y in zip(released[0],repeat[0],strict=True))
    def strip(packets):
        return [item for packet in packets for item in packet["recent"]]
    matching_pictures = sum(x==y for x,y in zip(strip(released[1]),strip(repeat[1]),strict=True))
    assert matched==299 and matching_pictures==1196 and a["closing"]==b["closing"]
    assert b["prior"]==870 and b["revised"]==910
    assert reports["live/A"]["decisions"]==reports["live/B"]["decisions"]==149
    overall = Counter("contradicted" if "contradicted" in v else "corroborated" if "corroborated" in v else "unresolved"
                      for v in unique.values())
    outcome = dict(flights=reports, matching_repeat_controls=matched,matching_repeat_pictures=matching_pictures,
                   unique_intermediate_stops=dict(overall),intermediate_stops=sum(map(len,ledger.values())),
                   unique_one_picture_increases_left_unconfirmed=len(single_frame),
                   ordinary_cli=ordinary_cli(fresh,b,repeat[0]))
    return outcome, ledger


if __name__ == "__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    for name in ("archived","fresh","source"):
        cli.add_argument(name,type=Path)
    cli.add_argument("--write",action="store_true")
    args=cli.parse_args()
    sys.path.insert(0,str(args.source.resolve()))
    outcome, ledger = run(args.archived,args.fresh)
    for filename,value in (("results.json",outcome),("intermediate-stops.json",ledger)):
        path=HERE/filename
        if args.write:
            path.write_text(json.dumps(value,indent=2)+"\n")
        else:
            assert read(path)==value
    print(outcome["unique_intermediate_stops"],outcome["matching_repeat_controls"],outcome["matching_repeat_pictures"])
