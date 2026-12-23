"""Rebuild the trial from the release, score all twelve pairs, and replay the earlier camera checks."""

from concurrent.futures import ThreadPoolExecutor
import os
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
HEALTH = HERE.parent
os.environ["SDCP_CLEARANCE_STUDY"] = HERE.name
sys.path.insert(0, str(HEALTH / "racing-side-clearance"))
from replay_pairs import fetch, read, replay_pairs, unpack_archive


def verify(root):
    players = replay_pairs(root, HERE, "racing-costly-turn-height-trials")
    parents = []
    sources = []
    for parent in ("preserve-stripe-ticks", "clear-the-whole-turn"):
        directory = root / parent
        parents.append(directory)
        study = HEALTH / parent
        receipts = read(study / "archives.json")
        repeats = (
            read(study / "repeats.json") if (study / "repeats.json").exists() else {}
        )
        for name in ("open6", "order4"):
            group = (
                "primary-repeat" if name in repeats.get("primary", []) else "primary"
            )
            folder = directory / group
            folder.mkdir(exist_ok=True, parents=True)
            sources.append((folder, name, receipts[group][name]))
    stock = root / "stock"
    stock.mkdir()
    official = read(HEALTH / "next-program-clearance/archives.json")["stock"]
    sources.extend(
        (stock, name, official[name])
        for name in ("blarglike", "cavebots", "asteroid_capitalist")
    )

    def restore(item):
        dest, name, row = item
        archive = dest / (name + ".tar.zst")
        fetch(row["url"], archive)
        unpack_archive(row, archive, dest / name)
        archive.unlink()

    with ThreadPoolExecutor(3) as pool:
        list(pool.map(restore, sources))
    hextris = root / "hextris.tar.zst"
    fetch(
        read(HEALTH.parent / "rotating-hexagon/thumbnail/archives.json")["assets"][
            "cameras"
        ]["url"],
        hextris,
    )
    for arguments in (
        (HERE / "camera_choices.py", *parents, players, "--check"),
        (
            HEALTH / "keep-turn-direction/other_games.py",
            stock,
            hextris,
            players,
            "--study",
            HERE,
            "--check",
        ),
    ):
        subprocess.run([sys.executable, *arguments], check=True)


if __name__ == "__main__":
    verify(Path(sys.argv[1]).resolve())
