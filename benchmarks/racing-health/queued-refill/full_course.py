"""Play the unchanged organizer courses through one frozen notebook on native Linux."""
import json
import subprocess
import sys
import tarfile
from hashlib import sha256
from pathlib import Path
from runpy import run_path
from build import BASE, BENCH, HERE, build
from score import assess

DAY = "2026-12-27"
CIRCUITS = {"stock": {"off_line": 10}, "starters": dict.fromkeys(("blarglike","cavebots","asteroid_capitalist"), .5)}


def native(root, circuit, role, *, trial_builder=build, trial_dir=HERE, course_seed=None,
           prepare_reader=None):
    selected = root/"input"
    prepare = run_path(str(BENCH/"submission-output/public-roster/hosted-linux/prepare.py"))["stage"]
    pins = json.loads((BASE/"package.json").read_bytes())
    prepare(selected, notebook_release={**pins,"release":"faint-piece-colors"}, keep_source_archive=True)
    kit, source = selected/"kit", selected/"source"
    bundle = selected
    if role == "trial":
        bundle = root/"trial"
        pins = trial_builder(selected/"practice-source.tar.gz", kit, bundle)
        assert pins == json.loads((trial_dir/"package.json").read_bytes())
    book = bundle/"sdcp-contest.ipynb"
    assert sha256(book.read_bytes()).hexdigest() == pins["notebook"]
    if prepare_reader is not None:
        prepare_reader(source)
    out = root/"evidence"
    out.mkdir()
    sys.path.insert(0, str(source))
    from practice_racing_course import racing_course

    for game,minutes in CIRCUITS[circuit].items():
        folder = root/game
        replay = root/(game+"-replay")
        with racing_course(kit, game, course_seed) as (dataset, layout):
            subprocess.run([sys.executable,"-B",BENCH/"unfamiliar-paddle/play.py",source,dataset,book,folder,game,
                            "--minutes",str(minutes),"--day",DAY,"--published"], check=True)
            if layout is not None:
                (folder/"layout.json").write_text(json.dumps(layout, indent=2)+"\n")
        subprocess.run([sys.executable,"-B",BENCH/"unfamiliar-paddle/camera_replay.py",folder,book,replay,
                        "--official",kit,"--practice-source",source],check=True)
        recorded = json.loads((folder/"practice.json").read_bytes())
        checked = json.loads((replay/"comparison.json").read_bytes())
        turns = [json.loads(row) for row in (folder/"turns.jsonl").read_bytes().splitlines()]
        actions = [[t["frame"],t["tool"],t["params"]] for t in turns]
        run = {"role":role, "game":game,"minutes":minutes,"day":DAY,"seed":recorded["seed"],
               "notebook":pins["notebook"], "peak":recorded["practice_score"], "raw":recorded["raw_score"],
               "organizer_output":recorded["gateway_row"],"seconds":recorded["game_s"],"replay":checked,
               "decisions":len(turns),"missed":recorded["decision_grid"]["unobserved_points"],
               "errors":recorded["agent_errors"],"dropped":recorded["dropped"],"refused":recorded["refused"],
               "receipts":sum(t["previous"].get("ok") is True for t in turns),
               "actions_sha256":sha256(json.dumps(actions,sort_keys=True,separators=(",",":")).encode()).hexdigest()}
        if prepare_reader is not None:
            run["practice_reader"] = sha256((source / "practice_notebook.py").read_bytes()).hexdigest()
        assert recorded["notebook_sha256"]==pins["notebook"] and checked["notebook"]==pins["notebook"]
        assert checked["matching_controls"]==checked["verified_requests"]==len(turns) and checked["status"]=="matched"
        if game=="off_line":
            run["race"]=assess(folder,kit,source,day=DAY,salt=None)[0]
        name=role+"-"+game
        (out/(name+".json")).write_text(json.dumps(run,indent=2)+"\n")
        with tarfile.open(out/(name+".tar.gz"),"x:gz",compresslevel=2) as archive:
            for path in sorted(folder.iterdir()):
                if path.name!="notebook":
                    archive.add(path,arcname=str(Path(game)/path.name))
            for name in ("comparison.json","comparisons.jsonl"):
                archive.add(replay/name,arcname="replay/"+name)


if __name__=="__main__":
    native(Path(sys.argv[1]).resolve(),sys.argv[2],sys.argv[3])
