"""Verify the captured controls and recompute the timing threshold from seven paired runs."""
import gzip
from hashlib import sha256
import json
from pathlib import Path
from statistics import median
import sys

import polars as pl
from bench import digest

HERE = Path(__file__).resolve().parent


def check(host):
    ids=json.loads((HERE/"identity.json").read_bytes())
    assert sha256((HERE/"last-catch.patch").read_bytes()).hexdigest()==ids["patch"]
    gates=json.loads((HERE/"foundation.json").read_bytes())
    assert gates["parent"]==ids["parent"] and gates["parent_agent"]==ids["parent_agent"]
    assert [(r["script"],r["exit"]) for r in gates["ordered_runtime_gates"]]==[(f"tests/verify_phase_{i}.sh",0) for i in range(1,7)]
    doc=json.loads(gzip.decompress((HERE/"capture.json.gz").read_bytes()))
    obs, turns, receipt = doc["navigator"],doc["turns"],doc["practice"]
    assert len(doc["official"])==1
    game=doc["official"][0]
    assert receipt["notebook_sha256"]==ids["parent"] and receipt["source_sha256"]==ids["parent_agent"]
    assert (receipt["game"],receipt["practice_date"],receipt["game_s"])==("blarglike","2026-07-23",30)
    assert game["game_id"]==receipt["game"] and game["status"]=="ok" and receipt["seed"]==game["seed"]
    assert pl.read_parquet(HERE/"submission.parquet").to_dicts()==[receipt["gateway_row"]]
    assert len(obs)==len(turns)==receipt["steps"]==game["steps"]
    assert [r["frame"] for r in obs]==list(range(4,600,4))
    calls, answers = [], []
    for row,o in zip(turns,obs,strict=True):
        assert (o["frame"],o["elapsed_s"],o["image"])==(row["frame"],row["seconds"],row["image_sha256"])
        assert o["last_action"] == (row["previous"] or {})
        assert (o["returned"]["tool"],o["returned"]["params"])==(row["tool"],row["params"])
        for c in o["rescue"]:
            assert len(c["cells"])==600 and c["cells"][c["player"]]=="@" and c["cells"][c["stairs"]]==">"
            calls.append(c)
        answers.append(o["returned"])
    focus=next(r for r in obs if r["frame"]==512)
    assert focus["image"]==sha256((HERE/"mac-frame-512.jpg").read_bytes()).hexdigest()
    given=json.loads((HERE/"asset.json").read_bytes())
    pics=len({r["image"] for r in obs})
    assert (len(answers),len(calls),pics)==(given["decisions"],given["rescue_calls"],given["pictures"])
    replay=json.loads((HERE/"replay.json").read_bytes())
    assert (replay["actions_sha256"],replay["reached_calls_sha256"])==(digest(answers),digest(calls))
    assert (replay["decisions"],replay["calls"],replay["pictures"])==(len(answers),len(calls),pics)
    expected={"rescue":(len(calls),digest([c["result"] for c in calls])),"navigator":(len(answers),digest(answers))}
    data=json.loads((HERE/(host+"-pairs.json")).read_bytes())
    assert data["host"]==host and len(data["pairs"])==7
    for i,pair in enumerate(data["pairs"]):
        assert pair["order"]==(["candidate","parent"] if i%2==0 else ["parent","candidate"])
        for role in pair["order"]:
            for mode,raw in pair["timings"][role].items():
                assert (raw["calls"],raw["sha256"])==expected[mode]
                assert raw["cpu_ns"]>0 and raw["elapsed_ns"]>0
    def ratio(mode,clock):
        return median(p["timings"]["candidate"][mode][clock]/p["timings"]["parent"][mode][clock] for p in data["pairs"])
    timing={m:{clock:round(100*(ratio(m,clock)-1),2) for clock in ("elapsed_ns","cpu_ns")} for m in expected}
    assert timing==data["percent_change"]
    cases=json.loads((HERE/"cases.json").read_bytes())
    assert all(d["ordered_pairs"]==d["open_cells"]**2 for d in cases.values())
    return dict(host=host,photographs=pics,controls=len(answers),real_rescue_calls=len(calls),
                original_room_pairs=cases["linux-frame-512"]["ordered_pairs"],percent_change=timing,
                passed_rescue_cpu=ratio("rescue","cpu_ns")<=0.85)


if __name__=="__main__":
    print(json.dumps(check(sys.argv[1]),indent=2))
