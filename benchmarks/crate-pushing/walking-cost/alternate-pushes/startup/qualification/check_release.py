"""Rebuild the practice selection checks from the two frozen releases and original records."""
from argparse import ArgumentParser
import gzip
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import subprocess
import sys
import tarfile
from tempfile import TemporaryDirectory

from circuit import BENCH, CRATES, HERE, STUDY, read
from measure_circuit import measure

PREVIOUS = CRATES / "pictured-movement"
SENTENCES = BENCH / "worded-game-starts/direction-bindings/sentences"


def extract(archive, dest):
    with tarfile.open(archive) as tar:
        tar.extractall(dest,filter="data")


def pins(package, release):
    pin=read(release/"release.json")
    assert sha256((package/"sdcp-contest.ipynb").read_bytes()).hexdigest()==pin["notebook"]
    assert sha256((package/"practice-source.tar.gz").read_bytes()).hexdigest()==pin["source"]
    return pin


def source_changes(before, after):
    inventories=[]
    books=[]
    for package in (before,after):
        with tarfile.open(package/"practice-source.tar.gz") as src:
            inventories.append({m.name:sha256(src.extractfile(m).read()).hexdigest() for m in src if m.isfile()})
        books.append(read(package/"sdcp-contest.ipynb"))
    x,y=inventories
    changed=sorted(k for k in x.keys()|y.keys() if x.get(k)!=y.get(k))
    assert changed==["agent.py","crate_puzzle.py","tests/test_startup_rules.py","tests/test_warehouse_footsteps.py"]
    a,b=books
    aa,bb=a.pop("cells"),b.pop("cells")
    assert a==b and [c["id"] for c in aa]==[c["id"] for c in bb]
    modified=[c["id"] for c,d in zip(aa,bb,strict=True) if c!=d]
    assert modified==["agent","crate-puzzle"]
    return dict(files=changed,changed_cells=modified,cells=len(aa))


def compare_briefs(before, after):
    reports=[]
    for path,release in ((before,PREVIOUS),(after,STUDY)):
        with tarfile.open(path/"worded-briefs.tar.gz") as tar:
            report=json.load(tar.extractfile("results.json"))
        assert report["notebook"]==read(release/"release.json")["notebook"]
        reports.append(report)
    old,new=reports
    assert all(old[k]==new[k] for k in ("original_request","picture","rows","reference","outcomes","frame"))
    valid=[r for r in new["rows"] if not r["style"].startswith("invalid")]
    unsure=[r for r in new["rows"] if r["style"].startswith("invalid")]
    assert len(valid)==216 and all(r["correct"] and r["actual"]==r["expected"] and r["actual"][0]=="press_key" for r in valid)
    assert len(unsure)==8 and all(r["actual"]==["skip",{}] for r in unsure)
    return dict(picture=new["picture"],correct=len(valid),ambiguous_waits=len(unsure))


def native_history(before, after, walking):
    result=run_path(str(SENTENCES/"compatibility.py"))["audit"](before, after, previous_release=PREVIOUS, new_release=STUDY)
    result_rows={}
    for order in ("forward","reverse"):
        compared=result["paired"][order]
        changed={}
        total=0
        for idx,episode in enumerate(compared["episodes"],1):
            name=f"{order}-{idx:02}.jsonl.gz"
            with gzip.open(after/name,"rt") as fresh, gzip.open(walking/"previous"/name,"rt") as parent:
                for a,b in zip(fresh,parent,strict=True):
                    assert json.loads(a)==json.loads(b)
                    total+=1
            if episode["differences"]:
                game=episode["name"]
                changed[game]=changed.get(game,0)+len(episode["differences"])
        assert total==6418 and compared["same"]==6382 and changed=={"warehouse":36}
        result_rows[order]=dict(episodes=len(compared["episodes"]),requests=total,matching_walking_planner=total,
                                matching_selected=compared["same"],changes_from_selected=changed)
    return result_rows


def verify(before, after):
    old,new=pins(before,PREVIOUS),pins(after,STUDY)
    old_assets=read(PREVIOUS/"archives.json")
    for name in ("ubuntu-boundaries.tar.gz","worded-briefs.tar.gz"):
        assert sha256((before/name).read_bytes()).hexdigest()==old_assets[name]["sha256"]
    subprocess.run([sys.executable,STUDY/"verify.py",after,before],check=True)
    subprocess.run([sys.executable,STUDY/"compare_histories.py",after/"startup-compatibility.tar.gz",
                    before/"ubuntu-boundaries.tar.gz"],check=True)
    source=source_changes(before,after)
    hosted=read(STUDY/"hosted.json")
    wire=read(HERE/"serialization.json")
    package=read(STUDY/"package.json")
    assert hosted["release_notebook"]==new["notebook"]==wire["released_sha256"]
    assert hosted["source_cells"]==wire["cells"]==source["cells"]==27
    assert hosted["compiled_helpers_in_output"]==package["native_helpers"] and len(package["native_helpers"])==6
    assert hosted["status"]=="COMPLETE" and hosted["is_private"] and not any(hosted[k] for k in ("enable_gpu","enable_tpu","enable_internet"))
    assert hosted["competition_sources"]==["generalist-gaming-agent"] and hosted["output"]["rows"]==[{"game_id":"placeholder","score":0.0}]
    assert package["installed_tests"]==892 and "Ran 892 tests" in (STUDY/"installed-tests.txt").read_text()
    assert (STUDY/"installed-tests.txt").read_text().rstrip().endswith("OK")
    stock={}
    for host in ("mac","ubuntu"):
        circuit=read(STUDY/(host+"-stock.json"))
        assert circuit["passed"] and set(circuit["games"])=={"off_line","blarglike","cavebots","asteroid_capitalist"}
        assert all(g["matching_controls"]==g["matching_pictures"]==149 for g in circuit["games"].values())
        stock[host]={"matched_controls":596,"matched_pictures":596,"save_layouts":circuit["save_layouts"]}
    assert stock["ubuntu"]["save_layouts"]==["flat","nested"]
    with TemporaryDirectory() as temp:
        d=Path(temp)
        for source_dir,filename,dest in ((before,"ubuntu-boundaries","old"),(after,"ubuntu-boundaries","new"),
                                       (after,"startup-compatibility","walking"),(after,"changed-controls","circuit"),
                                       (after,"hidden-target","hidden")):
            extract(source_dir/(filename+".tar.gz"),d/dest)
        stage=read(d/"new/stage.json")
        assert stage["notebook"]==new["notebook"] and stage["source"]==new["source"]
        history=native_history(d/"old",d/"new",d/"walking")
        controls=measure(d/"circuit")
        assert controls==read(HERE/"changed-controls.json")
        hidden=run_path(str(PREVIOUS/"qualification/hidden_target.py"))["check"](d/"hidden",after/"sdcp-contest.ipynb",STUDY/"release.json")
        assert hidden==read(HERE/"hidden-target.json")
    return dict(old_release=old["release"],release=new["release"],notebook=new["notebook"],source=source,
                installed_tests=package["installed_tests"],stock=stock,hosted_version=hosted["version"],history=history,
                documented_keys=compare_briefs(before,after),hidden_target_win_s=hidden["raw_camera"]["win"]["seconds"],
                changed_control_circuit=controls["passed"],qualified=bool(controls["passed"] and all(
                    read(STUDY/(host+".json"))["target_thresholds_met"] for host in ("ubuntu","mac"))))


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    p.add_argument("previous",type=Path)
    p.add_argument("candidate",type=Path)
    p.add_argument("--write",type=Path)
    a=p.parse_args()
    result=verify(a.previous,a.candidate)
    if a.write:
        a.write.write_text(json.dumps(result,indent=2)+"\n")
    else:
        assert result==read(HERE/"qualification.json")
    print(result)
    if not result["qualified"]:
        raise SystemExit(1)
