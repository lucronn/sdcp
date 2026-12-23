"""Download the pinned native cameras and independently rebuild and check each experimental notebook."""

from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import subprocess
import sys
from runner import CASES, HERE, ROLES, PARENTS, SUITE, read, pin, stage_parents
from prepare import fetch
from race_archives import unpack_archive


def audit(folder, players, case):
    for part in (*ROLES, "kit"):
        link = folder / part
        dest = players / part
        if link.is_symlink():
            assert link.resolve() == dest.resolve()
        else:
            link.symlink_to(dest, target_is_directory=True)
    for role in ROLES:
        p = folder / (role + "-audit.json")
        before = read(p)
        subprocess.run(
            [sys.executable, HERE / "runner.py", folder, case, "--audit", role],
            check=True,
        )
        assert read(p) == before
    print(case, "both experimental notebooks reproduced", flush=True)


def verify(root):
    subprocess.run([sys.executable, HERE / "vertical_keys.py", "--check"], check=True)
    root.mkdir()
    players = root / "players"
    stage_parents(players)
    builds = root / "builds"
    builds.mkdir()
    frozen = read(HERE / "builds.json")
    for case in CASES:
        assert pin(builds / case, players, case) == frozen[case]
    sources = []
    all_archives = read(HERE / "archives.json")
    expected = {"first": set(CASES)}
    if (HERE / "repeats.json").exists():
        expected["repeat"] = set(read(HERE / "repeats.json"))
    assert {g: set(rows) for g, rows in all_archives.items()} == expected
    for group, rows in all_archives.items():
        dest = root / group
        dest.mkdir()
        sources.extend((dest, n, r, True) for n, r in rows.items())
    for role, study in PARENTS.items():
        assets = read(study / "archives.json")
        repeats = (
            read(study / "repeats.json") if (study / "repeats.json").exists() else {}
        )
        for n in SUITE["roads"]:
            group = "primary-repeat" if n in repeats.get("primary", []) else "primary"
            dest = root / role / group
            dest.mkdir(parents=True, exist_ok=True)
            sources.append((dest, n, assets[group][n], False))

    def restore(job):
        dest, case, row, native = job
        archive = dest / (case + ".tar.zst")
        archive.write_bytes(fetch(row["url"]))
        unpack_archive(row, archive, dest / case)
        if native:
            audit(dest / case, builds / case, case)

    with ThreadPoolExecutor(2) as pool:
        list(pool.map(restore, sources))
    subprocess.run(
        [
            sys.executable,
            HERE / "choices.py",
            root / "release",
            root / "trial",
            "--check",
        ],
        check=True,
    )
    subprocess.run(
        [
            sys.executable,
            HERE / "outcome.py",
            root,
            root / "release",
            root / "trial",
            players,
            "--check",
        ],
        check=True,
    )


if __name__ == "__main__":
    verify(Path(sys.argv[1]).resolve())
