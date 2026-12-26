"""Check the source diff, historical actions and evidence for the public selection."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import tarfile

HERE = Path(__file__).resolve().parent
STUDY = HERE.parent
BENCH = STUDY.parents[1]
PREVIOUS = BENCH/"worded-game-starts/direction-bindings/sentences"


def read(path):
    return json.loads(path.read_bytes())


def digest(data):
    return sha256(data).hexdigest()


def identity(before, after):
    packages=[]
    books=[]
    for path,study in ((before,PREVIOUS),(after,STUDY)):
        release=read(study/"release.json")
        archive=path/"practice-source.tar.gz"
        book=path/"sdcp-contest.ipynb"
        assert digest(archive.read_bytes()) == release["source"] and digest(book.read_bytes()) == release["notebook"]
        with tarfile.open(archive) as bundle:
            files={m.name:digest(bundle.extractfile(m).read()) for m in bundle if m.isfile()}
        packages.append(files)
        books.append(read(book))
    prev,now=packages
    files=[name for name in sorted(prev.keys()|now.keys()) if prev.get(name)!=now.get(name)]
    assert files==["crate_puzzle.py","tests/test_pictured_directions.py"]
    one,two=books
    a,b=one.pop("cells"),two.pop("cells")
    assert one==two and [c["id"] for c in a]==[c["id"] for c in b]
    changed=[c["id"] for c,d in zip(a,b,strict=True) if c!=d]
    assert changed==["crate-puzzle"]
    return dict(files={n:{"previous":prev.get(n),"candidate":now[n]} for n in files},total_cells=len(a),changed_cells=changed)


def history(before, after):
    audit=run_path(str(PREVIOUS/"compatibility.py"))["audit"]
    return audit(before,after,previous_release=PREVIOUS,new_release=STUDY)


def briefs(before_archive, candidate_results):
    expected = read(PREVIOUS/"archives.json")["sentences-briefs.tar.gz"]["sha256"]
    assert digest(before_archive.read_bytes()) == expected
    with tarfile.open(before_archive) as bundle:
        before = json.load(bundle.extractfile("results.json"))
    after = read(candidate_results)
    assert before["notebook"] == read(PREVIOUS/"release.json")["notebook"]
    assert after["notebook"] == read(STUDY/"release.json")["notebook"]
    for key in ("picture","original_request","rows","reference","outcomes","frame"):
        assert before[key] == after[key]
    valid = [r for r in after["rows"] if not r["style"].startswith("invalid")]
    invalid = [r for r in after["rows"] if r["style"].startswith("invalid")]
    assert len(valid) == 216 and all(r["correct"] and r["actual"][0] == "press_key" for r in valid)
    assert len(invalid) == 8 and all(r["actual"] == ["skip",{}] for r in invalid)
    return dict(notebook=after["notebook"], original_request=after["original_request"], picture=after["picture"],
                valid_keypresses=len(valid), ambiguous_or_unrelated_waits=len(invalid), outcomes=after["outcomes"])


def qualification():
    pkg=read(STUDY/"package.json")
    release=read(STUDY/"release.json")
    hosted=read(STUDY/"hosted.json")
    wire=read(HERE/"serialization.json")
    archives=read(STUDY/"archives.json")
    histories=read(HERE/"compatibility.json")
    game=read(HERE/"hidden-target.json")
    source=read(HERE/"identity.json")
    stock={host:read(HERE/(host+"-stock.json")) for host in ("mac","ubuntu")}
    public_games={"off_line","blarglike","cavebots","asteroid_capitalist"}
    checks={}
    for host in ("mac","ubuntu"):
        games=read(STUDY/(host+".json"))["games"]
        checks[host+"_steady_and_mirrored_warehouses"]=all(
            games[case+"-candidate"]["win"] and games[case+"-candidate"]["notebook"]==release["notebook"] and
            games[case+"-selected"]["notebook"]==read(PREVIOUS/"release.json")["notebook"] and
            bool(games[case+"-selected"]["win"]) == (case=="ordinary") and
            all(games[case+"-candidate"][key]==games[case+"-selected"][key] for key in ("opening","seed","brief","frames"))
            for case in ("ordinary","horizontal","both","transfer"))
    checks["stock_ubuntu"]=stock["ubuntu"]["passed"] and set(stock["ubuntu"]["games"])==public_games and all(
        g["qualifies"] and g["matching_controls"]==g["matching_pictures"]==g["installed"]["turns"]==g["trial"]["turns"]==149
        and g["installed"]["value"]==g["trial"]["value"] for g in stock["ubuntu"]["games"].values())
    checks["independent_mac_run_reported"]=set(stock["mac"]["games"])==public_games and stock["mac"]["kit_files"]==stock["ubuntu"]["kit_files"]==102
    words=read(HERE/"briefs.json")
    checks["documented_movement_keys"] = (words["notebook"]==release["notebook"] and words["valid_keypresses"]==216 and words["ambiguous_or_unrelated_waits"]==8)
    checks["two_save_layouts"]=sorted(stock["ubuntu"]["save_layouts"])==["flat","nested"]
    checks["prior_decisions_in_both_orders"]=all(len(histories["paired"][order]["episodes"])==32 and
                 histories["paired"][order]["same"]==6418 and not histories["paired"][order]["different"] for order in ("forward","reverse"))
    checks["ordinary_hidden_target"]=game["notebook"]==release["notebook"] and (game["visible_targets_before"],game["visible_targets_after"])==(3,4) and (
        game["normal_entry"]["matching_controls_and_pictures"]==59 and game["raw_camera"]["win"]["crates"]==4 and game["raw_camera"]["win"]["confirmed"])
    checks["private_offline_cpu_save"]=(hosted["status"]=="COMPLETE" and hosted["is_private"] and
        not any(hosted[key] for key in ("enable_internet","enable_gpu","enable_tpu")) and hosted["competition_sources"]==["generalist-gaming-agent"]
        and hosted["release_notebook"]==pkg["notebook"]==release["notebook"]==wire["released_sha256"]
        and hosted["source_cells"]==source["total_cells"]==27 and hosted["compiled_helpers_in_output"]==pkg["native_helpers"]
        and len(pkg["native_helpers"])==6 and hosted["output"]["rows"]==[{"game_id":"placeholder","score":0.0}])
    checks["source_and_installed_tests"]=(pkg["source"]==release["source"] and pkg["parent"]==read(PREVIOUS/"release.json")["source"]
        and source["changed_cells"]==["crate-puzzle"] and pkg["installed_tests"]==888
        and "Ran 888 tests" in (STUDY/"installed-tests.txt").read_text() and (STUDY/"installed-tests.txt").read_text().rstrip().endswith("OK"))
    checks["raw_evidence"]={"mac-cameras.tar.gz","ubuntu-cameras.tar.gz","mac-stock.tar.gz","ubuntu-stock.tar.gz","ubuntu-boundaries.tar.gz",
        "hidden-target.tar.gz","worded-briefs.tar.gz","practice-source.tar.gz","sdcp-contest.ipynb"} <= archives.keys() and (
        archives["sdcp-contest.ipynb"]["sha256"]==release["notebook"] and archives["practice-source.tar.gz"]["sha256"]==release["source"])
    return dict(release=release["release"],notebook=release["notebook"],checks={k:bool(v) for k,v in checks.items()},passed=all(checks.values()))


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    subs=p.add_subparsers(dest="command",required=True)
    for mode in ("identity","history","briefs","qualification"):
        sub=subs.add_parser(mode)
        for arg in (("before","after","output") if mode!="qualification" else ("output",)):
            sub.add_argument(arg,type=Path)
    args=p.parse_args()
    if args.command=="qualification":
        result=qualification()
    else:
        result={"identity":identity,"history":history,"briefs":briefs}[args.command](args.before,args.after)
    args.output.write_text(json.dumps(result,indent=2)+"\n")
    if args.command=="qualification":
        print(json.dumps(result,indent=2))
        raise SystemExit(0 if result["passed"] else 1)
