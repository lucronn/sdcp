"""Recompute the selection decision from both original circuits and the returned notebook."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import tarfile
from tempfile import TemporaryDirectory

from courts import HERE, PINS
from evidence import BENCH, check, read
from returned import check as check_kaggle
from control_labels import compare


def verify(assets, baselines, kit, results):
    results.mkdir(parents=True,exist_ok=True)
    book=assets/"sdcp-contest.ipynb"
    source=assets/"practice-source.tar.gz"
    assert sha256(source.read_bytes()).hexdigest()==PINS["trial"]["source"]
    organizer = read(BENCH/"submission-output/public-roster/hosted-linux/inputs.json")
    for name, digest in organizer["files"].items():
        assert sha256((kit/name).read_bytes()).hexdigest() == digest, name
    hosts={}
    for host in ("mac","ubuntu"):
        hosts[host]=check(assets/("qualification-"+host+".tar.gz"),baselines/(host+"-stock.tar.gz"),
                          kit,book,host,assets/(host+"-wide-trial.tar.gz"))
        (results/(host+".json")).write_text(json.dumps(hosts[host],indent=2)+"\n")
    mac=assets/"qualification-mac.tar.gz"
    saved=check_kaggle(assets/"qualification-kaggle.tar.gz",mac)
    (results/"kaggle.json").write_text(json.dumps(saved,indent=2)+"\n")
    with TemporaryDirectory() as temp:
        root=Path(temp)
        with tarfile.open(mac) as f:
            f.extractall(root/"mac",filter="data")
        with tarfile.open(assets/"exchanged-labels.tar.gz") as f:
            f.extractall(root/"control",filter="data")
        correct = root/"mac/games/mirrored-inverted-trial"
        labels = compare(correct, root/"control")
        first = root/"first-control"
        with tarfile.open(assets/"exchanged-labels-first.tar.gz") as f:
            f.extractall(first, filter="data")
        observed = compare(correct, first, allow_incomplete=True)["exchanged"]
        packets = read(first/"pictures.json")
        seen_turns = {packet["frame"] for packet in packets}
        seen_pictures = {round(t*20) for packet in packets for t,_ in packet["recent"]}
        observed["missing_turns"] = sorted(set(range(4,1200,4)) - seen_turns)
        observed["missing_pictures"] = sorted(set(range(1,1197)) - seen_pictures)
        (results/"first-label-control.json").write_text(json.dumps(observed,indent=2)+"\n")
        def moves(folder):
            return [(row["frame"],row["tool"],row["params"]) for row in
                    (json.loads(line) for line in (folder/"turns.jsonl").read_bytes().splitlines())]
        a,b=(moves(root/"mac/games"/(case+"-trial")) for case in ("mirrored","mirrored-inverted"))
        assert len(a)==len(b)==299
        matched=sum(x==y for x,y in zip(a,b,strict=True))
    (results/"control-labels.json").write_text(json.dumps(labels,indent=2)+"\n")
    checks={}
    for host,r in hosts.items():
        checks[host]=dict(courts=all(c["passed"] for c in r["cases"].values()),
                          four_public_games=all(v["qualifies"] for v in r["stock"].values()),
                          wire_requests=sum(r["wire_requests"].values()))
    checks["ubuntu"]["save_layouts"]=hosts["ubuntu"]["saves"]
    hosted_replays=sum(v["matching_controls"] for v in saved["replays"].values())
    summary=dict(releases=PINS,hosts=checks,organizer_files=len(organizer["files"]),returned_kaggle_controls=hosted_replays,
                 same_controls_after_inversion=matched,
                 eligible=(all(r["passed"] for r in hosts.values()) and hosted_replays==598
                           and hosts["ubuntu"]["saves"]==["flat","nested"]))
    (results/"qualification.json").write_text(json.dumps(summary,indent=2)+"\n")
    return summary


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("assets","previous_release_assets","official_kit","output"):
        p.add_argument(name,type=Path)
    a=p.parse_args()
    print(json.dumps(verify(a.assets,a.previous_release_assets,a.official_kit,a.output),indent=2))
