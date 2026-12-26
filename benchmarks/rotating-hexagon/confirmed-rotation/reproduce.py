"""Rebuild both public players and audit the five published Hextris camera archives."""

from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
PREVIOUS = HERE.parent / "visible-landing-pair"
sys.path.insert(0, str(PREVIOUS))
from verify import restore
from hosted import fetch, prepare, read


def verify(root):
    root.mkdir()
    players = root / "players"
    prepare(players, HERE, "test_confirm_rotation.py")
    inputs = [players / "release", players / "trial", players / "kit"]
    published = read(HERE / "archives.json")
    for name in ("practice-source.tar.gz", "sdcp-contest.ipynb"):
        assert (players / "portable" / name).read_bytes() == fetch(
            published["assets"][name]["url"]
        )
    old = root / "original"
    restore(read(PREVIOUS / "archives.json")["assets"]["june"], old)
    subprocess.run(
        [
            sys.executable,
            HERE / "original.py",
            old / "evidence/first/release",
            *inputs,
            "--check",
        ],
        check=True,
    )
    native = root / "native"
    native.mkdir()
    for name in read(HERE / "courses.json"):
        out = native / name
        restore(published["assets"][name + ".tar.zst"], out)
        assert int(read(out / "evidence/host.json")["run"]) == published["run"]
    subprocess.run(
        [sys.executable, HERE / "assess.py", native, *inputs, "--check"], check=True
    )
    subprocess.run(
        [
            sys.executable,
            HERE / "landings.py",
            native,
            players / "trial",
            players / "kit",
            "--check",
        ],
        check=True,
    )


if __name__ == "__main__":
    verify(Path(sys.argv[1]).resolve())
