"""Recheck both original stock schedules and calculate the AC power sampling coverage."""
import argparse
from datetime import datetime
import json
from pathlib import Path
from statistics import median
import sys
from tempfile import TemporaryDirectory


def read(path):
    return json.loads(path.read_bytes())


def measure(study,repo):
    sys.path.insert(0,str(study))
    from check_stock import check
    repeat=study/"powered-repeat"
    first=check(study,repo)
    assert first==read(study/"stock-results.json")
    with TemporaryDirectory() as output:
        view=Path(output)
        (view/"linux-build.json").symlink_to(study/"linux-build.json")
        (view/"stock").symlink_to(repeat/"stock",target_is_directory=True)
        second=check(view,repo)
    assert read(repeat/"stock/notebook.json")==read(study/"stock/notebook.json")
    assert read(repeat/"stock/kit.json")==read(study/"stock/kit.json")
    assert read(repeat/"stock/provenance.json")==read(study/"stock/provenance.json")
    before,after=first["full"],second["full"]
    pairs=[]
    for old,new in zip(before["games"],after["games"],strict=True):
        assert old["game"]==new["game"] and old["requested_s"]==new["requested_s"]==600
        assert old["scheduled_decisions"]==new["scheduled_decisions"]==2999
        pairs.append(dict(game=old["game"],first_s=old["game_s"],repeat_s=new["game_s"],
                          first_applied=old["applied_replies"],repeat_applied=new["applied_replies"],
                          repeat_drawn_frames=new["drawn_frames"],repeat_raw=new["raw_score"],
                          repeat_parquet=new["parquet_score"],repeat_problems=new["problems"]))
    power=read(repeat/"host-power.json")
    samples=power["samples"]
    assert len(samples)>1
    times=[datetime.fromisoformat(s["utc"]).timestamp() for s in samples]
    gaps=[b-a for a,b in zip(times,times[1:])]
    assert all(gap>0 for gap in gaps)
    launch=read(repeat/"stock/launch.json")
    edge=datetime.fromisoformat(launch["started_utc"]).timestamp()
    coverage=dict(samples=len(samples),first_utc=samples[0]["utc"],last_utc=samples[-1]["utc"],
                  median_gap_s=round(median(gaps),2),maximum_gap_s=round(max(gaps),2),
                  maximum_clock_difference_s=round(max(abs((when-times[0])-s["elapsed_s"]) for s,when in zip(samples,times)),2),
                  first_sample_minus_launch_s=round(times[0]-edge,2),
                  last_sample_minus_expected_finish_s=round(times[-1]-(edge+launch["wall_s"]),2),
                  all_samples_ac=all(s["source"]=="AC Power" for s in samples))
    continuous=(coverage["all_samples_ac"] and coverage["maximum_gap_s"]<=75 and coverage["maximum_clock_difference_s"]<=10 and
                abs(coverage["first_sample_minus_launch_s"])<=75 and abs(coverage["last_sample_minus_expected_finish_s"])<=75)
    return dict(notebook=read(repeat/"stock/notebook.json")["sha256"],first_qualified=before["qualified"],
                repeat_qualified=after["qualified"],power_observations_cover_run=continuous,power=coverage,
                repeat_gateway_wall_s=after["gateway_wall_s"],repeat_participant=after["participant"],
                saves=second["saves"],games=pairs)


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("study",type=Path)
    cli.add_argument("repo",type=Path)
    cli.add_argument("--record",action="store_true")
    args=cli.parse_args()
    study=args.study.resolve()
    result=measure(study,args.repo.resolve())
    file=study/"powered-repeat/results.json"
    if args.record:
        file.write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")
    else:
        assert read(file)==result
    print(json.dumps(result,indent=2))
