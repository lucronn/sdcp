"""Reconstruct the two live comparisons and CPU summaries from the published evidence."""
import argparse
from hashlib import sha256
import gzip
import json
from math import ceil
import re
from pathlib import Path
from statistics import median
import tarfile
from tempfile import TemporaryDirectory

from games import HERE, audit, read
from measure import CASES, LANES


def live_timing(records):
    times = {}
    for game in ("court_a","court_b"):
        times[game] = {}
        for lane in LANES:
            folder = records/(game+"-"+lane)
            turns=[json.loads(v) for v in (folder/"turns.jsonl").read_bytes().splitlines()]
            clocks=[json.loads(v) for v in (folder/"decision-timings.jsonl").read_bytes().splitlines()]
            assert len(clocks)==len(turns)
            cpu,wall,relay=[],[],[]
            for row,turn in zip(clocks,turns,strict=True):
                assert row["ok"] and row["frame"]==turn["frame"] and abs(row["relay_ms"]-turn["relay_ms"])<.001
                assert row["agent_thread_cpu_ns"]>=0 and row["agent_wall_ns"]>=0
                cpu.append(row["agent_thread_cpu_ns"]/1e6)
                wall.append(row["agent_wall_ns"]/1e6)
                relay.append(row["relay_ms"])
            times[game][lane]={name:{"median_ms":median(values),"p95_ms":sorted(values)[ceil(len(values)*.95)-1]}
                               for name,values in (("participant_cpu",cpu),("participant_wall",wall),("gateway",relay))}
    return times


def verify(assets):
    pins=read(HERE/"archives.json")
    for name,info in pins.items():
        blob=(assets/name).read_bytes()
        assert len(blob)==info["bytes"] and sha256(blob).hexdigest()==info["sha256"], name
    package=read(HERE/"package.json")
    assert pins["sdcp-contest.ipynb"]["sha256"]==package["notebook"]
    assert pins["practice-source.tar.gz"]["sha256"]==package["source"]
    both = {}
    first_camera = None
    for host in ("mac","ubuntu"):
        with TemporaryDirectory() as td:
            root=Path(td)
            with tarfile.open(assets/(host+"-courts.tar.gz")) as archive:
                archive.extractall(root,filter="data")
            actual=audit(root)
            assert read(HERE/("fresh-"+host+".json")) == actual
            assert read(HERE/"live-latency.json")[host] == live_timing(root)
        summary=read(HERE/("timing-"+host+".json"))
        with gzip.open(assets/(host+"-outlines.json.gz"),"rt") as file:
            evidence=json.load(file)
        if first_camera is None:
            first_camera = evidence
        else:
            assert evidence == first_camera, "The same archived camera produced different outline receipts"
        for case in CASES:
            run=summary[case]
            raw=evidence[case]["records"]
            assert len(raw)==run["masks"] and len(raw)>0
            assert sum(r["updated"] for r in raw)==run["updated"]
            assert sum(r["pixels"] for r in raw)==run["pixels"]
            assert all(0 <= r["updated"] <= r["pixels"] and re.fullmatch("[0-9a-f]{64}", r["sha256"])
                       for r in raw)
            medians={k:median(run["samples_ms"][k]) for k in LANES}
            assert all(len(run["samples_ms"][k])==7 for k in LANES)
            assert run["medians_ms"]==medians and run["matched"]==149
            assert 1-medians["trial"]/medians["parent"]==run["reduction"]
        both[host]=dict(live={k:v["passed"] for k,v in actual.items()},
                        cpu_target={case:summary[case]["reduction"]>=.10 for case in CASES[:2]})
    return both


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("assets",type=Path)
    print(json.dumps(verify(p.parse_args().assets),indent=2))
