"""Audit every scheduled decision and reconcile missed turns with the gateway and participant clocks."""
import argparse
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent


def audit(folder, role):
    import polars as pl
    record = json.loads((folder / "practice.json").read_bytes())
    pins = json.loads((HERE / "packages.json").read_bytes())["scheduled"]
    assert record["notebook_sha256"] == pins["parent" if role == "selected" else "notebook"]
    assert (record["game_s"],record["practice_date"],record["practice_seed_salt"]) == (
        600,"2032-09-19","cave-full-price-sept19-v1")
    rows = list(map(json.loads,(folder/"turns.jsonl").read_text().splitlines()))
    frames = [r["frame"] for r in rows]
    assert len(frames) == record["steps"] and frames == sorted(set(frames))
    assert all(f % 4 == 0 and 4 <= f <= 11996 for f in frames)
    missing = sorted(set(range(4,12000,4)).difference(frames))
    declared = record["decision_grid"]
    assert declared["observed_points"] == len(rows) and declared["unobserved_points"] == len(missing)
    gaps = []
    known = []
    for a, b in zip(rows, rows[1:]):
        f, n = a["frame"], b["frame"]
        receipt = b["previous"]
        assert receipt["ok"] is True and receipt["tool"] == a["tool"] and receipt["frame"] == n
        assert not any(receipt.get(k) for k in ("error","notice","dropped","replaced"))
        assert f < receipt["run_frame"] <= receipt["received_frame"] <= n
        if n == f+4:
            continue
        skipped = list(range(f+4,n,4))
        known += skipped
        clock = b.get("preceding_gap_clock")
        event = {"order_frame":f,"next_frame":n,"tool":a["tool"],"missing":skipped,
                 "run_frame":receipt["run_frame"],"received_frame":receipt["received_frame"]}
        if clock and "intervals" in clock:
            i = clock["intervals"]
            names=("prepare_ns","ready_to_agent_ns","agent_ns","agent_to_return_ns")
            assert sum(i[k] for k in names) == i["elapsed_ns"]
            assert (clock["issued_frame"],clock["next_frame"],clock["missed"]) == (f,n,len(skipped))
            assert i["agent_ns"] == clock["participant"]["agent_wall_ns"]
            assert abs(i["elapsed_ns"]/1e6 - a["relay_ms"]) < .001
            event["timing_ms"] = {k.removesuffix("_ns"):round(i[k]/1e6,4) for k in (*names,"elapsed_ns")}
            event["clock_accounting"] = clock["accounting"]
        gaps.append(event)
    assert known == missing
    official, = pl.read_parquet(folder/"submission.parquet").to_dicts()
    assert official == record["gateway_row"]
    return {"seed":record["seed"],"notebook":record["notebook_sha256"],"role":role,"expected":2999,
            "observed":len(rows),"preceding_successful_receipts":len(rows)-1,"missing":missing,
            "errors":{k:record[k] for k in ("dropped","refused","agent_errors")},
            "complete_schedule":not missing and not any(record[k] for k in ("dropped","refused","agent_errors")),
            "gaps":gaps,"official":official,"raw":record["raw_score"]}


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("game",type=Path)
    parser.add_argument("role",choices=("selected","trial"))
    args=parser.parse_args()
    print(json.dumps(audit(args.game,args.role),indent=2))
