"""Run the registered Fifteen games in the organizer's browser and retain every outcome."""
import argparse
import asyncio
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import tarfile
from urllib.request import urlopen

HERE = Path(__file__).resolve().parent
STUDY = HERE.parent
PREVIOUS = STUDY.parent / "portable-digits/browser-regular"
ROSTER = STUDY.parents[1] / "submission-output/public-roster"
SDK_URL = "https://raw.githubusercontent.com/YohanJaya/generalist-gaming-agent/f610df2b725f7e4cbb3c44183455a10e7abed0c7/"
PUZZLE_URL = "https://www.chiark.greenend.org.uk/~sgtatham/puzzles/js/fifteen."
BOARDS = {3: (914627, 840), 4: (352919, 800)}
FIRST_TIMINGS = "16cac524a679cdfb3fab6751843a12facc34cdd137b20a4ab19ebfd9bc4eab49"

sys.path[:0] = [str(STUDY), str(PREVIOUS)]
from check_measurements import check as check_timings
from live_digits import game
from rebuild import build
from verify_live import check as check_games


def load(path):
    return json.loads(path.read_bytes())


def save(path, data):
    path.write_text(json.dumps(data, indent=2) + "\n")


def fetch(item):
    url, path, expected = item
    with urlopen(url, timeout=45) as response:
        data = response.read()
    if sha256(data).hexdigest() != expected:
        raise ValueError(f"Unexpected source digest for {url}")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)


def sources(root):
    manifest = load(HERE / "sources.json")
    fixture = root / "fixture"
    sdk = root / "sdk"
    with ThreadPoolExecutor(max_workers=5) as pool:
        list(pool.map(fetch, [(SDK_URL + path, sdk / path, digest)
                             for path, digest in manifest["sdk"].items()]))
    shutil.copytree(sdk, fixture)
    registry = ROSTER / "games.json"
    assert sha256(registry.read_bytes()).hexdigest() == manifest["registry"]
    shutil.copyfile(registry, fixture / "games.json")
    for ext, digest in manifest["puzzle"].items():
        fetch((PUZZLE_URL + ext, fixture / "assets/tiles" / ("fifteen." + ext), digest))


async def play(root):
    os.environ.update(GGA_HEADLESS="1", GGA_ROOT=str(root / "fixture"))
    sys.path[:0] = [str(root / "fixture"), str(root / "candidate")]
    output = root / "live"
    output.mkdir()
    for role, side in [("parent", 3), ("candidate", 3), ("candidate", 4), ("parent", 4)]:
        seed, width = BOARDS[side]
        await game(root, output, role, side, seed, width)


def suites(root):
    empty = root / "empty-font-profile"
    (empty / "fonts").mkdir(parents=True)
    results = {}
    for role in ("parent", "candidate"):
        for profile in ("ordinary", "minimal"):
            env = dict(os.environ, PYTHONPATH=str(root / "fixture"))
            if profile == "minimal":
                env.update(XDG_DATA_HOME=str(empty), XDG_DATA_DIRS=str(empty))
            name = f"suite-{role}-{profile}.txt"
            with (root / name).open("x") as log:
                proc = subprocess.run([sys.executable, "-m", "unittest", "discover", "-s", "tests"],
                                      cwd=root / role, env=env, stdout=log, stderr=subprocess.STDOUT)
            expected = 495 if role == "candidate" else 492
            output = (root / name).read_text()
            results[f"{role}-{profile}"] = {"exit_code": proc.returncode, "log": name,
                                            "passed": proc.returncode == 0 and f"Ran {expected} tests" in output
                                                      and output.rstrip().endswith("OK")}
    return results


def run(root):
    assert sys.platform == "linux"
    timings = STUDY / "linux-first.json"
    assert sha256(timings.read_bytes()).hexdigest() == FIRST_TIMINGS
    assert check_timings(STUDY, timings)["qualified_for_live"]
    root.mkdir()
    ids = load(STUDY / "frozen.json")
    shutil.copyfile(STUDY / "frozen.json", root / "frozen.json")
    sources(root)
    for role, folder in [("parent", PREVIOUS), ("candidate", STUDY)]:
        archive = folder / "practice-source.tar.gz"
        assert sha256(archive.read_bytes()).hexdigest() == load(folder / "frozen.json")["source"]
        build(archive, root / role, root / (role + ".ipynb"), ids[role])
    from playwright.sync_api import sync_playwright
    with sync_playwright() as driver:
        browser = driver.chromium.launch()
        save(root / "system.json", {"linux": platform.freedesktop_os_release()["PRETTY_NAME"],
                                   "arch": platform.machine(), "python": platform.python_version(),
                                   "chromium": browser.version})
        browser.close()
    asyncio.run(play(root))
    checked = check_games(root / "live", ids, BOARDS)
    save(root / "fresh-games.json", checked)
    suite_results = suites(root)
    save(root / "suites.json", suite_results)
    result = {"fresh_games": checked["met_fresh_criteria"],
              "source_suites": all(s["passed"] for s in suite_results.values())}
    print(json.dumps(result), flush=True)
    save(root / "result.json", result)
    if not all(result.values()):
        raise RuntimeError("One or more registered fresh-game or source-suite criteria failed")


def archive_evidence(root):
    archive = root / "linux-live.tar.gz"
    with tarfile.open(archive, "x:gz", compresslevel=3) as bundle:
        paths = [root / name for name in ("system.json", "live", "fresh-games.json", "suites.json", "result.json")]
        for path in paths + sorted(root.glob("suite-*.txt")):
            if path.exists():
                bundle.add(path, arcname=path.name)
    (root / "linux-live.sha256").write_text(f"{sha256(archive.read_bytes()).hexdigest()}  {archive.name}\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("work", type=Path)
    target = parser.parse_args().work.resolve()
    if target.exists():
        raise FileExistsError(target)
    try:
        run(target)
    finally:
        if target.exists():
            archive_evidence(target)
