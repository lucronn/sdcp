"""Grade both native notebooks after their stock course and starter games finish."""
import json
from pathlib import Path
import sys

GAMES=("off_line","blarglike","cavebots","asteroid_capitalist")


def compare(root):
    games={}
    for game in GAMES:
        rows={}
        for role in ("selected","trial"):
            path,=list(root.rglob(role+"-"+game+".json"))
            out=json.loads(path.read_bytes())
            assert (out["role"],out["game"])==(role,game)
            rows[role]=out
        old,new=rows["selected"],rows["trial"]
        assert (old["day"],old["seed"])==(new["day"],new["seed"])
        expected_seconds=600 if game=="off_line" else 30
        expected_decisions=expected_seconds*5-1
        complete=all(r["seconds"]==expected_seconds and r["decisions"]==expected_decisions
                     and r["receipts"]==expected_decisions-1 and not any(r[k] for k in ("errors","refused","dropped","missed"))
                     for r in rows.values())
        card={"complete":complete,"decisions":[old["decisions"],new["decisions"]],
              "scores":[old["peak"],new["peak"]],"same_recorded_controls":old["actions_sha256"]==new["actions_sha256"]}
        if game=="off_line":
            a,b=old["race"],new["race"]
            assert a["opening"]==b["opening"] and a["course"] is None and b["course"] is None
            points=[r["score"]["value"] for r in (a,b)]
            crashes=[len(r["crash_scores"]) for r in (a,b)]
            card.update(points=points,crashes=crashes,stripe_frames=[r["stripe"].get("green",0) for r in (a,b)],
                        passed=complete and points[1]>=points[0] and crashes[1]<=crashes[0])
        else:
            card["same_score"] = old["peak"].get("value")==new["peak"].get("value") and old["organizer_output"]==new["organizer_output"]
            card["passed"] = complete and card["same_score"] and card["same_recorded_controls"]
        games[game]=card
    return {"games":games,"qualified":all(r["passed"] for r in games.values())}


if __name__=="__main__":
    print(json.dumps(compare(Path(sys.argv[1])),indent=2))
