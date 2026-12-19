"""Open a temporary copy of the external browser puzzle and close only that copy."""
import argparse
import os
from pathlib import Path
import re
import signal
import subprocess
import time


def open_game(folder, board):
    if not re.fullmatch(r"[3-9]x[3-9][cr]#[0-9]+", board):
        raise ValueError("Invalid upstream board description")
    folder.mkdir()
    value = "https://www.chiark.greenend.org.uk/~sgtatham/puzzles/js/flip.html#" + board
    (folder/"launch-url.txt").write_text(value+"\n")
    env = dict(os.environ, XDG_RUNTIME_DIR="/run/sdcp-desktop", WAYLAND_DISPLAY="wayland-0")
    with (folder/"browser.log").open("w") as log:
        child = subprocess.Popen(["/usr/bin/chromium", "--ozone-platform=wayland", "--disable-dev-shm-usage",
                                  "--disable-background-networking", "--no-first-run", "--no-default-browser-check",
                                  "--user-data-dir="+str(folder/"profile"), "--app="+value],
                                 stdin=subprocess.DEVNULL, stdout=log, stderr=log, start_new_session=True, env=env)
    (folder/"browser.pid").write_text(str(child.pid)+"\n")


def close_game(folder):
    pid = int((folder/"browser.pid").read_text())
    proc = Path("/proc")/str(pid)
    if not proc.exists():
        return
    args = (proc/"cmdline").read_bytes().replace(b"\0", b" ").split()
    if ("--user-data-dir=" + str(folder/"profile")).encode() not in args:
        raise RuntimeError("Browser no longer belongs to this test")
    os.kill(pid, signal.SIGTERM)
    for attempt in range(80):
        if not proc.exists() or not (proc/"cmdline").read_bytes():
            return
        time.sleep(.1)
    raise RuntimeError("The temporary browser is still exiting")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder",type=Path)
    parser.add_argument("--board")
    args = parser.parse_args()
    if args.board:
        open_game(args.folder.resolve(), args.board)
    else:
        close_game(args.folder.resolve())
