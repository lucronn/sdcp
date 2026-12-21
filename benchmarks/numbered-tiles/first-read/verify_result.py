"""Check each saved board and recalculate all first-read timings from the individual measurements."""
import argparse
import json
from pathlib import Path
from statistics import median
import tarfile


def check(study, portable, report):
    identity=json.loads((study/"frozen.json").read_bytes())
    assert report["notebooks"]==identity
    assert report["only_changed_functions"]==["ink_number","label_shape","number_models"]
    with tarfile.open(portable/"original-boards.tar.gz") as original:
        labels=json.load(original.extractfile("boards.json"))
    pictures={r["jpeg"]:r for r in labels}
    assert len(pictures)==32
    results=[]
    if report["system"]=="Linux":
        assert set(report["profiles"])=={"ordinary","minimal"}
    for name,profile in report["profiles"].items():
        readers=profile["readers"]
        for role in ["parent","candidate"]:
            values=readers[role]["boards"]
            assert len(values)==32 and {r["jpeg"] for r in values}==set(pictures)
            for item in values:
                label=pictures[item["jpeg"]]
                assert label["board"]==item["expected"] and label["reserved"]==item["reserved"]
            assert readers[role]["exact"]==sum(v["read"]==v["expected"] for v in values)
            if name=="minimal":
                assert not any(readers[role]["fonts"].values())
        shape_match=readers["parent"]["templates"]==readers["candidate"]["templates"]
        positions_match=all(reader["exact"]==32 for reader in readers.values())
        assert set(readers["parent"]["templates"])=={"0","3","4"}
        assert profile["same_templates"]==shape_match and profile["correct_boards"]==positions_match
        results.extend([shape_match,positions_match])
        assert set(profile["first_boards"])=={"3","4"}
        for key,side in profile["first_boards"].items():
            label=pictures[side["jpeg"]]
            assert label["host"]=="VPS" and label["position"]=="initial" and key==str(label["side"])
            assert side["seed"]==label["seed"]=={"3":108,"4":40219}[key]
            pairs=side["samples"]
            assert len(pairs)==9
            for i,pair in enumerate(pairs):
                assert pair["pair"]==i+1 and pair["order"]==(["parent","candidate"] if i%2==0 else ["candidate","parent"])
                assert all(pair[role][measure]>0 for role in ["parent","candidate"] for measure in ["cpu_ms","wall_ms"])
            times={role:{metric:round(median(p[role][metric] for p in pairs),3) for metric in ("cpu_ms","wall_ms")}
                   for role in ("parent","candidate")}
            assert side["medians"]==times
            wins=sum(p["candidate"]["cpu_ms"]<p["parent"]["cpu_ms"] for p in pairs)
            fraction=1-times["candidate"]["cpu_ms"]/times["parent"]["cpu_ms"]
            assert side["paired_cpu_wins"]==wins and round(100*fraction,2)==side["cpu_reduction_pct"]
            threshold=(fraction>=.15 and wins>=7) if name=="minimal" else fraction>=-.05
            assert side["met_timing"]==threshold
            results.append(threshold)
    assert report["meets_measured_criteria"]==all(results)
    return all(results)


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("study",type=Path)
    cli.add_argument("portable",type=Path)
    args=cli.parse_args()
    decision=json.loads((args.study/"decision.json").read_bytes())
    from hashlib import sha256
    assert sha256((args.study/"linux-readings.json").read_bytes()).hexdigest()==decision["first_measured_artifact_sha256"]
    identity=json.loads((args.study/"frozen.json").read_bytes())
    assert decision["tested"]==identity["candidate"] and decision["comparison"]==identity["parent"]
    assert sha256((args.study/"practice-source.tar.gz").read_bytes()).hexdigest()==identity["source"]
    for filename in ["mac-readings.json","linux-readings.json"]:
        report=json.loads((args.study/filename).read_bytes())
        passed=check(args.study,args.portable,report)
        if filename=="linux-readings.json":
            assert not passed and not decision["selected"] and decision["active_at_decision"]!=decision["tested"]
        print(filename,"recomputed registered outcome:",passed)
