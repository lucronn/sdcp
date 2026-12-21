"""Rebuild both the released code and its environment, then play the registered games."""
from datetime import datetime, timezone
from hashlib import file_digest
import json
import os
from pathlib import Path
import platform
import subprocess
import sys

ROOT = Path(__file__).resolve().parent


def fingerprint(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def build():
    src = ROOT / "src"
    identity = json.loads((ROOT / "identity.json").read_bytes())
    spec = json.loads((ROOT / "fixture.json").read_bytes())
    registry = ROOT / "fixture/games.json"
    assert fingerprint(registry) == "6b716b3f9a2384cce308238437d0af1f3d18fd1ecaab8decaa98e13fbde36c27"
    assert fingerprint(ROOT / "generalist-gaming-agent.zip") == spec["organizer"]
    for name, digest in spec["games"]["deck-source"]["files"].items():
        assert fingerprint(ROOT / "fixture/assets/board-1" / name) == digest, name
    for filename, key in [("parent.ipynb", "parent"), ("current.ipynb", "candidate"),
                          ("practice-source.tar.gz", "source"), ("src/agent.py", "agent")]:
        assert fingerprint(ROOT / filename) == identity[key], filename
    rebuilt = ROOT / "rebuilt.ipynb"
    subprocess.run([sys.executable, "build_submission.py", rebuilt], cwd=src, check=True)
    assert rebuilt.read_bytes() == (ROOT / "current.ipynb").read_bytes()
    cells = json.loads(rebuilt.read_bytes())["cells"]
    native = next(cell for cell in cells if cell["id"] == "native-helpers")
    subprocess.run([sys.executable, "-c", "".join(native["source"])], cwd=src, check=True)
    helpers = sorted(src.glob("*.so"))
    assert [h.name for h in helpers] == identity["native_helpers"]
    for helper in helpers:
        elf = helper.read_bytes()[:20]
        assert elf[:6] == b"\x7fELF\x02\x01" and int.from_bytes(elf[18:20], "little") == 183
    with (ROOT / "suite.txt").open("w") as log:
        subprocess.run([sys.executable, "-m", "unittest", "discover", "-s", "tests"],
                       cwd=src, env=dict(os.environ, PYTHONPATH=str(ROOT / "official")),
                       stdout=log, stderr=subprocess.STDOUT, check=True)
    log = (ROOT / "suite.txt").read_text()
    assert "Ran 491 tests" in log and log.endswith("OK\n")
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        browser_version = browser.version
        browser.close()
    report = dict(os=platform.freedesktop_os_release()["PRETTY_NAME"], arch=platform.machine(),
                  python=platform.python_version(), kernel=platform.release(),
                  browser=browser_version, organizer=spec["organizer"], fixture=fingerprint(registry),
                  fonts=subprocess.check_output(["dpkg-query","-W","fonts-dejavu-core","fonts-dejavu-mono"],text=True).splitlines(),
                  source=identity["source"], notebook=fingerprint(rebuilt), agent=identity["agent"],
                  helpers={h.name: fingerprint(h) for h in helpers}, tests=491)
    (ROOT / "linux-build.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report), flush=True)


def run_cards():
    schedule = [("parent-known","parent","2026-11-27","card-edges-nov27"),
                ("trial-known","current","2026-11-27","card-edges-nov27"),
                ("trial-fresh","current","2026-12-02","cards-two-pictures-dec02"),
                ("parent-fresh","parent","2026-12-02","cards-two-pictures-dec02")]
    receipts = []
    for name, book, day, salt in schedule:
        start = datetime.now(timezone.utc)
        with (ROOT / (name + ".log")).open("x") as log:
            proc = subprocess.run([sys.executable, ROOT / "play.py", ROOT / "src", ROOT / "fixture",
                ROOT / (book + ".ipynb"), ROOT / name, "board-1", "--minutes", "1", "--day", day,
                "--seed-salt", salt], stdout=log, stderr=subprocess.STDOUT)
        receipts.append(dict(game=name, notebook=fingerprint(ROOT / (book+".ipynb")), started=start.isoformat(),
                             finished=datetime.now(timezone.utc).isoformat(), exit_code=proc.returncode))
        (ROOT / "card-launches.json").write_text(json.dumps(receipts, indent=2)+"\n")
        print(receipts[-1], flush=True)
        if proc.returncode:
            raise SystemExit(proc.returncode)


if __name__ == "__main__":
    if sys.argv[1:] == ["build"]:
        build()
    elif sys.argv[1:] == ["cards"]:
        run_cards()
    else:
        raise SystemExit("Use build or cards")
