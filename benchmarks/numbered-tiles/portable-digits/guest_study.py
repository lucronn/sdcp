"""Qualify the actual source and normal notebook cells on a fresh Debian ARM64 guest."""
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import tarfile

from hashlib import sha256
from board_profile import measure
from rebuild import build
from scope_check import compare

ROOT=Path(__file__).resolve().parent


def record_suite(role,profile,env):
    log=ROOT/f"suite-{role}-{profile}.txt"
    with log.open("x") as out:
        result=subprocess.run([sys.executable,"-m","unittest","discover","-s","tests"],cwd=ROOT/role,
                              env=env,stdout=out,stderr=subprocess.STDOUT)
    return dict(exit_code=result.returncode,log=log.name)


def main():
    identity=json.loads((ROOT/"frozen.json").read_bytes())
    assert sha256((ROOT/"practice-source.tar.gz").read_bytes()).hexdigest()==identity["source"]
    assert sha256((ROOT/"parent-source.tar.gz").read_bytes()).hexdigest()=="15807f153014d3174919c8ace32909fa1b650765e0355c6b9b9f5ba0effd5fb6"
    empty=ROOT/"empty-font-profile";(empty/"fonts").mkdir(parents=True)
    official=ROOT/"official";sdk=ROOT/"sdk";fixture=ROOT/"fixture"
    sdk.mkdir();fixture.mkdir()
    for package in ("gga","kaggle_evaluation"):
        shutil.copytree(official/package,sdk/package)
        shutil.copytree(official/package,fixture/package)
    shutil.copyfile(official/"games.json",fixture/"games.json")
    assets=fixture/"assets/tiles";assets.mkdir(parents=True)
    upstream=json.loads((ROOT/"upstream.json").read_bytes())
    for ext,digest in upstream.items():
        name="fifteen."+ext
        assert sha256((ROOT/"upstream"/name).read_bytes()).hexdigest()==digest
        shutil.copyfile(ROOT/"upstream"/name,assets/name)
    # Preserve the standalone participant's first run in both font environments.
    suites={}
    for role,archive_name in [("parent","parent-source.tar.gz"),("candidate","practice-source.tar.gz")]:
        build(ROOT/archive_name,ROOT/role,ROOT/(role+".ipynb"),identity[role])
        for profile in ("minimal","ordinary"):
            env=dict(os.environ,PYTHONPATH=str(official))
            if profile=="minimal":
                env.update(XDG_DATA_DIRS=str(empty),XDG_DATA_HOME=str(empty))
            suites[role+"-"+profile]=record_suite(role,profile,env)
    (ROOT/"suites.json").write_text(json.dumps(suites,indent=2)+"\n")
    try:
        scope=compare(ROOT)
    except Exception as error:
        scope={"error": f"{type(error).__name__}: {error}"}
    (ROOT/"scope.json").write_text(json.dumps(scope,indent=2)+"\n")
    boards=measure(ROOT,ROOT/"parent.ipynb",ROOT/"candidate.ipynb")
    (ROOT/"arm-board-profile.json").write_text(json.dumps(boards,indent=2)+"\n")
    system=dict(os=platform.freedesktop_os_release()["PRETTY_NAME"],kernel=platform.release(),
                arch=platform.machine(),python=platform.python_version(),cpu_count=len(os.sched_getaffinity(0)))
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        browser=pw.chromium.launch()
        system["chromium"]=browser.version
        browser.close()
    (ROOT/"system.json").write_text(json.dumps(system,indent=2)+"\n")
    assert system["arch"]=="aarch64"
    print(json.dumps(suites),flush=True)
    print({k:(v["exact"],v["unread"],v["incorrect"]) for k,v in boards["profiles"].items()},flush=True)
    subprocess.run([sys.executable,ROOT/"live_digits.py",ROOT],cwd=ROOT,check=True)
    paths=["system.json","suites.json","scope.json","arm-board-profile.json","live"]
    paths.extend(v["log"] for v in suites.values())
    with tarfile.open(ROOT/"digits-evidence.tar.gz","x:gz",compresslevel=2) as out:
        for name in paths:
            out.add(ROOT/name,arcname=name)
    print(sha256((ROOT/"digits-evidence.tar.gz").read_bytes()).hexdigest(),flush=True)


if __name__=="__main__":
    main()
