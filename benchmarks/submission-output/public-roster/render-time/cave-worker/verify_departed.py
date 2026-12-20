"""Exercise a real exiting process whose Linux mount namespace has disappeared."""

import errno
import json
from pathlib import Path
import platform
import subprocess
import sys
from tempfile import TemporaryDirectory
import time

from guest_pressure import chrome_mounts


def verify():
    with TemporaryDirectory() as temp:
        root = Path(temp)
        active, departed = root / "chrome-live", root / "chrome-exit"
        active.symlink_to(sys.executable)
        departed.symlink_to(sys.executable)
        proc_root = root / "processes"
        proc_root.mkdir()
        with (
            subprocess.Popen([active, "-I", "-S", "-c", "import time; time.sleep(30)"]) as alive,
            subprocess.Popen([departed, "-I", "-S", "-c", "pass"]) as gone,
        ):
            try:
                for child in (alive, gone):
                    (proc_root / str(child.pid)).symlink_to(
                        f"/proc/{child.pid}", target_is_directory=True
                    )
                exited = proc_root / str(gone.pid)
                deadline = time.monotonic() + 5
                while (exited / "stat").read_text().split(") ", 1)[1][0] != "Z":
                    if time.monotonic() >= deadline:
                        raise TimeoutError("Child did not exit")
                    time.sleep(0.01)
                assert (exited / "comm").read_text().strip() == "chrome-exit"
                try:
                    (exited / "mountinfo").read_text()
                except OSError as error:
                    native_errno = error.errno
                else:
                    raise AssertionError(
                        "This kernel did not exhibit a departed mount namespace"
                    )
                assert native_errno in (errno.EINVAL, errno.ESRCH, errno.ENOENT)
                remaining = (
                    (proc_root / str(alive.pid) / "mountinfo").read_text().splitlines()
                )
                expected = {
                    line.split(" - ", 1)[1].split()[0]
                    for line in remaining
                    if line.split()[4] == "/tmp"
                }
                mounts, processes, missed = chrome_mounts(proc_root)
                assert processes == 2 and missed == 1 and set(mounts) == expected
                return dict(
                    kernel=platform.release(),
                    errno=native_errno,
                    examined=processes,
                    departed=missed,
                    surviving_mounts_matched=True,
                )
            finally:
                alive.terminate()


if __name__ == "__main__":
    print(json.dumps(verify(), indent=2))
