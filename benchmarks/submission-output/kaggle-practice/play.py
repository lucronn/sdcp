"""Run the frozen practice entrant with the four original public games on Kaggle."""

from argparse import Namespace
from contextlib import contextmanager
from hashlib import sha256
from importlib.metadata import version
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import tarfile
import time
import traceback

GAMES = {"off_line", "blarglike", "cavebots", "asteroid_capitalist"}


def digest(path):
    with path.open("rb") as f:
        import hashlib
        return hashlib.file_digest(f, "sha256").hexdigest()


def save(path, value):
    path.write_text(json.dumps(value, indent=2) + "\n")


def setup_browser(kit, work):
    wheels = kit / "kit/wheels"
    packages = work / "packages"
    browsers = work / "browsers"
    packages.mkdir()
    install = [sys.executable, "-m", "pip", "install", "--no-index", "--no-deps",
               "--target", str(packages), "--find-links", str(wheels)]
    subprocess.run(install + ["playwright==1.60.0", "pyee"], check=True)
    try:
        import greenlet
    except ImportError:
        subprocess.run(install + ["greenlet"], check=True)
    for pattern in ("chromium_headless_shell-*", "ffmpeg-*"):
        folder, = (kit / "kit/browsers").glob(pattern)
        shutil.copytree(folder, browsers / folder.name)
    shell, = browsers.glob("chromium_headless_shell-*/*/chrome-headless-shell")
    shell.chmod(0o755)
    for ffmpeg in browsers.glob("ffmpeg-*/ffmpeg-linux"):
        ffmpeg.chmod(0o755)
    libs = subprocess.run(["ldd", str(shell)], capture_output=True, text=True, check=True)
    if "not found" in libs.stdout:
        libroot = work / "browser-libs"
        for deb in sorted((kit / "kit/debs").glob("*.deb")):
            subprocess.run(["dpkg-deb", "-x", str(deb), str(libroot)], check=True)
        libdirs = [str(p) for p in libroot.glob("usr/lib/*-linux-gnu") if p.is_dir()]
        previous = os.environ.get("LD_LIBRARY_PATH")
        os.environ["LD_LIBRARY_PATH"] = ":".join(libdirs + ([previous] if previous else []))
    os.environ["PLAYWRIGHT_BROWSERS_PATH"] = str(browsers)
    sys.path.insert(0, str(packages))
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        browser = pw.chromium.launch(headless=True)
        name = browser.version
        browser.close()
    return {"playwright": version("playwright"), "chromium": name, "executable_sha256": digest(shell)}


@contextmanager
def record_observations():
    from practice_notebook import Observations
    original = Observations.record
    last_minute, attempts = {}, {}

    def record(self, log, packet, reply, elapsed_ms):
        original(self, log, packet, reply, elapsed_ms)
        frame = packet["frame"]
        # Retain the already delivered picture at selected game times.
        if (frame <= 240 and frame % 8 == 0) or frame % 600 == 0:
            folder = self.folder / "camera"
            folder.mkdir(exist_ok=True)
            (folder / f"{frame:05d}.jpg").write_bytes(packet["image"])
        minute = int(packet["elapsed_s"] // 60)
        if last_minute.get(self) == minute:
            return
        if self not in last_minute:
            attempts[self.game] = attempts.get(self.game, 0) + 1
        last_minute[self] = minute
        name = f"{frame:05d}.jpg"
        picture = self.folder / ("opening" if packet["elapsed_s"] <= 12 else "camera") / name
        if not picture.is_file():
            picture = self.folder / "progress" / name
            picture.parent.mkdir(exist_ok=True)
            picture.write_bytes(packet["image"])
        entry = dict(game=self.game, attempt=attempts[self.game], frame=frame,
                     seconds=packet["elapsed_s"], image=str(picture.relative_to(self.folder)),
                     sha256=sha256(packet["image"]).hexdigest())
        encoded = json.dumps(entry, separators=(",", ":"))
        with (self.folder / "progress.jsonl").open("a") as stream:
            stream.write(encoded + "\n")
        try:
            print("SDCP_OBSERVATION " + encoded, flush=True)
        except BrokenPipeError:
            pass

    Observations.record = record
    try:
        yield
    finally:
        Observations.record = original


def practice(work, kit, proof):
    from practice_notebook import practice as play
    args = Namespace(notebook=work / "entrant.ipynb", output=proof / "circuit", games="all",
                     minutes=10.0, practice_date=None, practice_seed_salt=None,
                     hash_frames=True, reuse_tool_catalog=False)
    with record_observations():
        play(args, kit)


def main(work, output):
    proof = work / "proof"
    proof.mkdir()
    pins = json.loads((work / "pins.json").read_bytes())
    result = {"status": "setup", "minute_receipts": True, "selected": pins["release"], "notebook": pins["notebook"],
              "source": pins["source"], "python": platform.python_version(),
              "architecture": platform.machine(), "cpus": len(os.sched_getaffinity(0))}
    started = time.monotonic()
    try:
        if digest(work / "entrant.ipynb") != pins["notebook"]:
            raise ValueError("The embedded participant differs from the selected release")
        enrolled = "generalist-gaming-agent"
        mounts = (Path("/kaggle/input/competitions") / enrolled, Path("/kaggle/input") / enrolled)
        kit = next((p for p in mounts if (p / "games.json").is_file()), None)
        if kit is None:
            raise FileNotFoundError("The attached competition has no mounted public games.json")
        for name, expected in pins["files"].items():
            if digest(kit / name) != expected:
                raise ValueError("Public competition file differs: " + name)
        registry = json.loads((kit / "games.json").read_bytes())
        if set(registry["games"]) != GAMES or registry["default_minutes"] != 10:
            raise ValueError("The mounted roster differs from the four public games")
        result.update(kit_files=len(pins["files"]), mount=str(kit))
        result.update(setup_browser(kit, work))
        sys.path.insert(0, str(work / "source"))
        result["status"] = "playing"
        result["schedule"] = {k: v for k, v in os.environ.items()
                              if k in ("GGA_PER_GAME_CAP_S","GGA_PER_GAME_SLACK_S","GGA_TOTAL_TIMEOUT_S")}
        if result["schedule"]:
            raise ValueError("Unexpected organizer time overrides")
        try:
            practice(work, kit, proof)
            result["status"] = "recorded"
        except RuntimeError as exc:
            if not (proof / "circuit/practice.json").is_file():
                raise
            result.update(status="recorded_with_errors", practice_error=str(exc))
    except Exception:
        result["error"] = traceback.format_exc()
        print(result["error"], flush=True)
    finally:
        result["wall_s"] = round(time.monotonic() - started, 3)
        server = proof / "circuit/notebook"
        result["helpers"] = sorted(p.name for p in server.glob("*.so"))
        if (server / "agent.py").is_file():
            result["agent"] = digest(server / "agent.py")
        save(proof / "machine.json", result)
        archive = output / "public-games.tar.gz"
        with tarfile.open(archive, "w:gz", compresslevel=3) as pack:
            for file in sorted(proof.rglob("*")):
                if file.is_file() and file.suffix in (".json",".jsonl",".parquet",".log",".jpg"):
                    pack.add(file, arcname=file.relative_to(proof))
        save(output / "practice-record.json", dict(**result, archive_sha256=digest(archive),
                                                  archive_bytes=archive.stat().st_size))
        print(result["status"], result["wall_s"], flush=True)


if __name__ == "__main__":
    main(Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve())
