"""Read the two independent host measurements before selecting a contest download."""
from hashlib import sha256
import json
from pathlib import Path
import sys
from statistics import median

public = Path(sys.argv[1])
def read(p):
    return json.loads(p.read_bytes())

package = read(public/"package.json")
decisions = {}
for host in ("mac", "ubuntu"):
    tests = (public/(host+"-tests.txt")).read_text()
    assert "Ran 994 tests" in tests and tests.strip().endswith("OK")
    courses = read(public/(host+"-comparison.json"))
    assert set(courses) == {"july","november","august"}
    roll = {}
    for name, data in courses.items():
        proofs = data["proofs"]
        assert proofs["dig"]["notebook"]==package["notebook"]
        assert {v["turns"] for v in proofs.values()} == {449}
        assert len({v["boards_sha256"] for v in proofs.values()}) == 1
        for role in ("selected","purchase"):
            for actual, original in zip(proofs["dig"]["digs"],proofs[role]["digs"],strict=True):
                assert all(actual[k]==original[k] for k in ("frame","point","distance","board","crops"))
        clocks=data["clocks"]
        assert len(clocks)==8
        saved={}
        for before in ("selected","purchase"):
            change=[100*(1-c["dig"]["total_ms"]/c[before]["total_ms"]) for c in clocks]
            assert median(change)==data["against_"+before]["median_cpu_saved_percent"]
            saved[before]=median(change)
        yes=(saved["selected"]>=3 and saved["purchase"]>0 and
             sum(c["dig"]["total_ms"]<c["selected"]["total_ms"] for c in clocks)>=6 and
             data["median_p95_ms"]["dig"]<=1.10*data["median_p95_ms"]["selected"])
        assert yes==data["qualifies"]
        roll[name]={"cpu_saved_percent":saved,"meets_timing_criteria":yes}
    march=read(public/(host+"-march.json"))
    assert march["matching_moves"]==149 and march["matching_pictures"]==596 and march["same_pictured_outcome"]
    assert all(march[role]["confirmed_previous_actions"]==148 for role in ("selected","trial"))
    assert march["trial"]["notebook"]==package["notebook"]
    decisions[host]=roll
both=all(c[m]["meets_timing_criteria"] for c in decisions.values() for m in ("july","november"))
hosted=read(public/"kaggle/hosted.json")
starters=read(public/"kaggle/starters.json")
assert hosted["status"]=="COMPLETE" and hosted["is_private"] and hosted["release_notebook"]==package["notebook"]
assert starters["returned"]==hosted["returned_sha256"] and len(starters["games"])==4
assert all(v["moves"]==149 and v["receipts"]==148 for v in starters["games"].values())
assert sha256((public/"kaggle/save-output.parquet").read_bytes()).hexdigest()==hosted["output"]["sha256"]
full=read(public/"long-digs.json")
assert sum(v["trial"]["controls"] for v in full.values())==5998
for v in full.values():
    assert all(v["selected"][k]==v["trial"][k] for k in v["trial"] if k!="decoder_calls")
print(json.dumps({"candidate":package["notebook"],"passes_registered_timing_maps_on_both_hosts":both,
                  "courses":decisions,"returned_starter_controls":596,"independent_full_game_controls":5998},indent=2))
