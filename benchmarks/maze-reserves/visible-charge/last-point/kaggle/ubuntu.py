"""Recreate the byte-identical hosted notebook on native Ubuntu and compare the original public clocks."""

from argparse import ArgumentParser
from pathlib import Path
import platform
from runpy import run_path
import shutil
import subprocess
import tarfile

from practice import HERE, BENCH, install, maze_clock, stock_clock
from records import bundle, digest, restore_notebook
from verify import compare, maze_compare, read, roster_passed, save


def asset(storage, name):
    config=read(HERE.parent/"archives.json")[name]
    out=storage/name
    subprocess.run(["gh","release","download","maze-last-point-pickup","-R","lucronn/sdcp",
                    "-p",name,"-D",storage],check=True)
    if out.stat().st_size!=config["bytes"] or digest(out)!=config["sha256"]:
        raise ValueError(f"Original release asset differs: {name}")
    return out


def run(root, case):
    evidence=root/"evidence"
    evidence.mkdir(parents=True)
    frozen=root/"original"
    pin=read(HERE.parent/"candidate.json")
    prepare=BENCH/"submission-output/public-roster/hosted-linux/prepare.py"
    run_path(str(prepare))["stage"](frozen,notebook_release=pin,keep_source_archive=True)
    run_path(str(BENCH/"four-in-a-row/build.py"))["install_helpers"](frozen)
    (frozen/"installed").symlink_to("source",target_is_directory=True)
    fetched=root/"returned"
    fetched.mkdir()
    hosted=read(HERE/"hosted.json")
    shutil.copyfile(HERE/"hosted.json",fetched/"hosted.json")
    shutil.copyfile(HERE/"hosted-placeholder.parquet",fetched/"submission.parquet")
    restore_notebook(frozen/"sdcp-contest.ipynb",hosted,fetched/"returned.ipynb")
    target,build=install(frozen,fetched,root/"play")
    baseline=root/"baseline"
    baseline.mkdir()
    storage=root/"assets"
    storage.mkdir()
    info=read(frozen/"stage.json")
    save(evidence/"environment.json",{"host":platform.platform(),"machine":platform.machine(),
        "verified_files":info["verified_files"],"game_assets":info["game_assets"],"notebook":pin["notebook"],
        "returned":digest(target/"sdcp-contest.ipynb"),"source":pin["source"]})
    work=root/"play"
    if case=="stock":
        with tarfile.open(asset(storage,"ubuntu-stock.tar.gz")) as archive:
            archive.extractall(baseline,filter="data")
        stock_clock(target,build,frozen/"kit",work)
        original=read(HERE.parent/"package.json")
        report=compare(original,hosted,baseline/"current",work/"stock/records/current")
        passed=roster_passed(report)
        saved=bundle(work,evidence/"ubuntu-kaggle-stock.tar.gz",stock=True)
    else:
        with tarfile.open(asset(storage,"ubuntu-diagnostic-practice-records.tar.gz")) as archive:
            archive.extractall(baseline,filter="data")
        original=baseline/"trial"
        old=asset(storage,"ubuntu-diagnostic-trial-decisions.zst")
        (original/"decisions.zst").hardlink_to(old)
        maze_clock(target,build,frozen/"kit",work,240)
        report=maze_compare(original,work/"maze",read(HERE.parent/"package.json"),hosted,
                            evidence/"pictures",seconds=240,expected_peak=408)
        passed=report["passed"]
        saved=bundle(work,evidence/"ubuntu-kaggle-maze.tar.gz",maze=True)
        report["recorded_stream"]={"sha256":digest(work/"maze/decisions.zst"),"bytes":(work/"maze/decisions.zst").stat().st_size}
        report["reference_stream"]={"sha256":digest(old),"bytes":old.stat().st_size}
    save(evidence/"report.json",{"case":case,"passed":passed,"measurement":report,"archive":saved})
    if not passed:raise SystemExit("First native game differed from its registered comparison")


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    cli.add_argument("root",type=Path)
    cli.add_argument("case",choices=["stock","maze"])
    a=cli.parse_args()
    run(a.root.resolve(),a.case)
