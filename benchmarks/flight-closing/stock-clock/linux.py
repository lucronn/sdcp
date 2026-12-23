"""Build both practice runners and compare their first full minute on the default stock flight."""
from argparse import ArgumentParser
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys

from balances import read, verify_witnesses

HERE = Path(__file__).resolve().parent
BENCH = HERE.parents[1]
sys.path.insert(0,str(BENCH/"submission-output/public-roster/hosted-linux"))
from prepare import stage


def build(root):
    pinned = read(BENCH/"first-person-maze/opening-bounds/stock-clock/inputs.json")
    stage(root,notebook_release=pinned)
    assert read(root/"stage.json")["verified_files"] == 102
    compact = root/"compact"
    shutil.copytree(root/"source",compact)
    subprocess.run(["patch","-p1","-i",HERE/"practice.patch"],cwd=compact,check=True)
    cell, = [c for c in read(root/"sdcp-contest.ipynb")["cells"] if c["id"] == "native-helpers"]
    env = {**os.environ,"PYTHONPATH":str(root/"kit")}
    for name,count in (("source",695),("compact",697)):
        source = root/name
        book = root/(name+".ipynb")
        subprocess.run([sys.executable,"build_submission.py",book],cwd=source,check=True)
        assert book.read_bytes() == (root/"sdcp-contest.ipynb").read_bytes()
        subprocess.run([sys.executable,"-c","".join(cell["source"])+"\nassert all(results.values())"],cwd=source,check=True)
        log = root/(name+"-tests.log")
        with log.open("w") as f:
            subprocess.run([sys.executable,"-m","unittest","discover","-s","tests"],cwd=source,
                           stdout=f,stderr=subprocess.STDOUT,env=env,check=True)
        text = log.read_text()
        assert f"Ran {count} tests in " in text and "skipped" not in text and text.rstrip().endswith("OK")


def compare(full, compact, source):
    base = json.loads(subprocess.check_output([sys.executable,HERE/"replay.py",source,full]))
    episode = read(compact/"practice.json")
    original = read(full/"practice.json")
    assert episode["notebook_sha256"] == base["notebook"] and episode["seed"] == base["seed"] == 708411611
    sys.path.insert(0,str(source))
    package = episode["flight_balance_pictures"]
    legs = [{**leg,"pictures":record["pictures"]} for leg,record in zip(episode["flight_earnings"]["legs"],package["legs"],strict=True)]
    for leg,record in zip(legs,package["legs"]):
        assert (leg["first_s"],leg["last_s"]) == (record["first_s"],record["last_s"])
    keys = verify_witnesses(legs,compact/package["directory"])
    files = list((compact/package["directory"]).glob("*.jpg"))
    assert {f.stem for f in files} == keys and len(keys) == package["unique_pictures"]
    assert sum(f.stat().st_size for f in files) == package["bytes"]
    def history(folder):
        rows = [json.loads(s) for s in (folder/"turns.jsonl").read_bytes().splitlines()]
        return {r["frame"]:(r["image_sha256"],r["tool"],r["params"]) for r in rows}
    old,new = history(full),history(compact)
    shared = sorted(old.keys() & new.keys())
    same_photos = sum(old[k][0] == new[k][0] for k in shared)
    same_controls = sum(old[k][1:] == new[k][1:] for k in shared)
    same = (same_photos == same_controls == len(shared) and old.keys() == new.keys())
    if same:
        assert original["flight_earnings"] == episode["flight_earnings"]
        assert [x["pictures"] for x in base["legs"]] == [x["pictures"] for x in legs]
    return {"notebook":base["notebook"],"seed":base["seed"],"same_clock":same,
            "shared":len(shared),"matching_pictures":same_photos,"matching_controls":same_controls,
            "first_picture_difference":next((k for k in shared if old[k][0] != new[k][0]),None),
            "first_control_difference":next((k for k in shared if old[k][1:] != new[k][1:]),None),
            "missing_in_earlier":sorted(new.keys()-old.keys()),"missing_in_revised":sorted(old.keys()-new.keys()),
            "earlier_steps":len(old),"revised_steps":len(new),"earlier_game_s":original["game_s"],"revised_game_s":episode["game_s"],
            "earlier_missing":original["decision_grid"]["unobserved_points"],"revised_missing":episode["decision_grid"]["unobserved_points"],
            "earlier_raw":base["raw"],"revised_raw":episode["raw_score"],"earlier_saved":base["submitted"],
            "revised_saved":episode["gateway_row"]["score"],"earlier_cash":base["sum_across_games"],
            "revised_cash":episode["flight_earnings"]["confirmed_dollars"],"revised_witnesses":package["unique_pictures"],
            "revised_bytes":package["bytes"],"earlier_photos":base["original_pictures"],"earlier_bytes":base["original_bytes"]}


def run(root):
    build(root)
    parent, compact = root/"full-first",root/"compact-second"
    subprocess.run([sys.executable,HERE/"capture.py",root,parent,"--minutes","1"],check=True)
    subprocess.run([sys.executable,root/"compact/practice_notebook.py",root/"sdcp-contest.ipynb",compact,
                    "--official",root/"kit","--games","asteroid_capitalist","--minutes","1","--hash-frames"],check=True)
    result = compare(parent,compact,root/"compact")
    result["host"] = {"system":platform.system(),"machine":platform.machine(),"workflow_run":os.getenv("GITHUB_RUN_ID")}
    (root/"comparison.json").write_text(json.dumps(result,indent=2)+"\n")
    print(result)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("root",type=Path)
    args = cli.parse_args()
    run(args.root.resolve())
