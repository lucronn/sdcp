"""Recompute the registered gates from the recorded samples and game results."""
import json
from pathlib import Path
from statistics import median

HERE=Path(__file__).resolve().parent
def read(name):
    return json.loads((HERE/name).read_bytes())

def qualify():
    missed=[]
    for host in ("mac","ubuntu"):
        clock=read(host+"-timing.json")
        rows=clock["samples"]
        assert [(row["pair"],row["role"]) for row in rows]==[
            (pair,role) for pair in range(1,7) for role in (
                ("selected","trial") if pair%2 else ("trial","selected"))]
        medians={role:{phase:median(r["ms"][phase]["cpu"] for r in rows if r["role"]==role)
                       for phase in ("active","after_win","total")} for role in ("selected","trial")}
        for role,phases in medians.items():
            counts=clock["counts"][role]
            assert counts["matched"]==449 and all(clock["medians_ms"][role][p]["cpu"]==m for p,m in phases.items())
            for p,row in counts["phases"].items():
                assert row["decodes"]==row["decisions"]-(row["identical"] if role=="trial" else 0)
        saved={p:1-medians["trial"][p]/medians["selected"][p] for p in medians["trial"]}
        ok=saved["total"]>=.35 and saved["after_win"]>=.7 and saved["active"]>=-.05
        assert saved==clock["decision_cpu_saved"] and ok==clock["passed"]
        if not ok:missed.append(host+" timing threshold")
        games=read(host+"-games.json")
        assert set(games)=={"tile","gap"}
        for name,seed in (("tile",814651),("gap",239764)):
            game=games[name]
            assert game["shuffle"]==seed and game["seconds"]==60
            a,b=(game["runs"][role] for role in ("selected","trial"))
            complete=all(g["turns"]==299 and g["clean_clock"] and not g["faults"] and not g["dropped"] and not g["refused"]
                         and g["won_s"] is not None and g["consecutive_solved_readings"]>=2 and g["changed_after_win"]==0
                         for g in (a,b))
            same=all(a[k]==b[k] for k in ("initial","final","won_s","confirmed_swaps"))
            equivalent=bool(game["passed"] and game["identical_opening"] and complete and same and game["matching_live_moves"]==299)
            assert game["equivalent"]==equivalent
            if not equivalent:missed.append(host+" fresh "+name)
    games=read("starters.json")["games"]
    assert len(games)==4 and all(r["due_receipts"]==148 and r["matching_pictures"]==r["matching_controls"]==149 and r["qualifies"] for r in games.values())
    hosted=read("kaggle/hosted.json")
    assert hosted["is_private"] and hosted["source_cells"]==27 and hosted["status"]=="COMPLETE"
    handoff=read("handoff.json")
    assert handoff["kaggle_returned"]==hosted["returned_sha256"] and handoff["one_server"]
    assert [(name,r["matched_actions"]) for name,r in handoff["episodes"].items()]==[("field-a",449),("board",449)]
    helpers=read("kaggle/helpers.json")
    assert read("../../submission-output/runner-and-fifteen/kaggle/helpers.json")==helpers
    assert read("boundary.json")["opening_decodes"]==2 and read("package.json")["installed_tests"]==951
    return {"parent":"runner-and-fifteen","trial":"numbered-picture-reuse","timing_and_live_passed":not missed,"missed":missed,
            "original_decisions_per_host":449,"fresh_live_games":8,"matched_starter_turns":596,"matched_kaggle_handoff_turns":898,
            "private_kaggle_version":hosted["version"],"installed_tests":951,"native_helpers":len(helpers)}

if __name__=="__main__":
    print(json.dumps(qualify(),indent=2))
