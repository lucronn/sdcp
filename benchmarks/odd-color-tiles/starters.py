"""Keep every observed starter decision and name each missing game-clock tick."""
from hashlib import sha256
import json
from pathlib import Path
import sys
import tarfile
from tempfile import TemporaryDirectory

import polars as pl

HERE=Path(__file__).resolve().parent
DATE="2033-06-15"
SALT="shade-starters-v1"
GAMES={"off_line","blarglike","cavebots","asteroid_capitalist"}


def read(path):
    return json.loads(path.read_bytes())


def lines(path):
    return [json.loads(line) for line in path.read_bytes().splitlines()]


def check(root, only=None, *, trial=HERE, date=DATE, salt=SALT):
    expected=[read(p/"package.json")["notebook"] for p in (trial,HERE.parent/"ring-stacking/confirmed-moves")]
    comparison=read(root/"comparison/comparison.json")
    assert [comparison["driver_notebook"],comparison["comparison_notebook"]]==expected
    witness=lines(root/"comparison/turns.jsonl")
    assert len({r["request_sha256"] for r in witness})==len(witness)
    assert all(len(bytes.fromhex(r["request_sha256"]))==32 for r in witness)
    circuit=read(root/"practice.json")
    episodes=circuit["episodes"] if only is None else [circuit]
    assert {e["game"] for e in episodes}== (GAMES if only is None else {only})
    official={e["game_id"]:e for e in read(root/"gga_run_details.json")["per_game_results"]}
    parquet=pl.read_parquet(root/"submission.parquet").to_dicts()
    assert sorted(parquet,key=lambda v:v["game_id"])==sorted((e["gateway_row"] for e in episodes),key=lambda v:v["game_id"])
    games={}
    for episode in episodes:
        game=episode["game"]
        folder=root/"games"/game if only is None else root
        assert episode==read(folder/"practice.json")
        assert (episode["game_s"],episode["practice_date"],episode["practice_seed_salt"],episode["notebook_sha256"])==(30,date,salt,expected[0])
        turns=lines(folder/"turns.jsonl")
        checks=[r for r in witness if r["game"]==game]
        assert len(checks)==len(turns)==episode["steps"]==official[game]["steps"]
        schedule=set(range(4,600,4))
        frames=[r["frame"] for r in turns]
        assert frames==sorted(set(frames)) and set(frames)<=schedule
        missing=sorted(schedule-set(frames))
        assert len(missing)==episode["decision_grid"]["unobserved_points"]
        matches=0
        for t,r in zip(turns,checks,strict=True):
            assert t["image_sha256"]==r["image_sha256"] and t["frame"]==r["frame"]
            assert r["driver"]=={"tool":t["tool"],"params":t["params"]}
            matches+=r["driver"]==r["comparison"]
        receipts=0
        for last,t in zip(turns,turns[1:]):
            ack=t["previous"]
            if ack.get("ok") and not ack.get("error") and ack["tool"]==last["tool"]:
                receipts+=1
        assert official[game]["status"]=="ok" and official[game]["score"]==episode["raw_score"]
        assert official[game]["normalized_score"]==episode["gateway_row"]["score"]
        score=episode["practice_score"]
        pic=score["picture"]
        if pic:
            assert sha256((folder/pic["image"]).read_bytes()).hexdigest()==pic["sha256"]
            assert any(t["frame"]==pic["frame"] and t["image_sha256"]==pic["sha256"] for t in turns)
        games[game]={"seed":episode["seed"],"moves":len(turns),"matched":matches,"receipts":receipts,
                     "score":score["value"],"unit":score["unit"],"missing_frames":missing,
                     "gap_receipts":episode["decision_grid"].get("gap_receipts",[]),"raw_score":official[game]["score"],
                     "agent_errors":episode["agent_errors"],"dropped":episode["dropped"],"refused":episode["refused"]}
    count=sum(g["moves"] for g in games.values())
    matched=sum(g["matched"] for g in games.values())
    assert count==comparison["observed"]==len(witness)
    if comparison["status"]=="matched_observations":
        assert matched==count==comparison["matched_prefix"] and comparison["first_stop"] is None
    return {"date":date,"salt":salt,"driver":expected[0],"comparison":expected[1],"status":comparison["status"],
            "observed":count,"matched":matched,"first_stop":comparison["first_stop"],"games":games}


def pack(first,extras,output,**conditions):
    result={"first":check(first,**conditions),"supplemental":{name:check(folder,name,**conditions) for name,folder in extras.items()}}
    with tarfile.open(output,"x:gz") as bundle:
        for name,root in [("first",first),*extras.items()]:
            files=[root/n for n in ("practice.json","submission.parquet","gga_run_details.json","comparison/turns.jsonl","comparison/comparison.json")]
            dirs=[root/"games"/g for g in GAMES] if name=="first" else [root]
            for d in dirs:
                files+=list(d.glob("*.jpg"))+[d/"turns.jsonl",d/"practice.json"]
            for f in sorted(set(files)):
                bundle.add(f,Path(name)/f.relative_to(root),recursive=False)
    with TemporaryDirectory() as temp,tarfile.open(output) as bundle:
        bundle.extractall(temp,filter="data")
        assert check(Path(temp)/"first",**conditions)==result["first"]
        assert all(check(Path(temp)/g,g,**conditions)==s for g,s in result["supplemental"].items())
    return result


if __name__=="__main__":
    print(json.dumps(check(Path(sys.argv[1]),sys.argv[2] if len(sys.argv)>2 else None),indent=2))
