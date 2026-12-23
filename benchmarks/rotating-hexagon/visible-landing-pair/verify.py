"""Independently rebuild and replay the four measured games and the recorded training pictures."""

from pathlib import Path
import subprocess
import sys

from hosted import HERE, PUZZLE, BENCH, fetch, prepare, read

sys.path.insert(0, str(BENCH / "racing-health/visible-lookahead"))
from race_archives import unpack_archive


def restore(entry, out):
    archive = out.with_suffix(".tar.zst")
    archive.write_bytes(fetch(entry["url"]))
    unpack_archive(entry, archive, out)
    archive.unlink()


def verify(root):
    root.mkdir()
    players = root / "players"
    prepare(players)
    published = read(HERE / "archives.json")["assets"]
    for role, file in [
        ("source", "practice-source.tar.gz"),
        ("notebook", "sdcp-contest.ipynb"),
    ]:
        assert (players / "portable" / file).read_bytes() == fetch(
            published[role]["url"]
        )
    courses = read(HERE / "courses.json")
    native = root / "native"
    native.mkdir()
    for name in courses:
        restore(published[name], native / name)
        host = read(native / name / "evidence/host.json")
        assert int(host["run"]) == published[name]["run"]
    subprocess.run(
        [sys.executable, HERE / "audit.py", native, players, "--check"], check=True
    )
    subprocess.run(
        [sys.executable, HERE / "choices.py", "fresh", native, players, "--check"],
        check=True,
    )
    subprocess.run(
        [sys.executable, HERE / "activations.py", native, players, "--check"],
        check=True,
    )
    prior = root / "earlier"
    prior.mkdir()
    originals = read(PUZZLE / "contest/archives.json")["assets"]
    for name in ("august", "october"):
        restore(originals[name], prior / name)
    subprocess.run(
        [sys.executable, HERE / "choices.py", "prior", prior, players, "--check"],
        check=True,
    )
    subprocess.run(
        [sys.executable, HERE / "road_history.py", players, "--check"], check=True
    )


if __name__ == "__main__":
    verify(Path(sys.argv[1]).resolve())
