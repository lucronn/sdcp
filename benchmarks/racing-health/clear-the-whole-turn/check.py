"""Rebuild the notebook and independently reproduce the photographed steering comparisons."""

from concurrent.futures import ThreadPoolExecutor
import os
from pathlib import Path
import shutil
import subprocess
import sys

HERE = Path(__file__).resolve().parent
HEALTH = HERE.parent
os.environ["SDCP_CLEARANCE_STUDY"] = HERE.name
sys.path.insert(0, str(HEALTH / "racing-side-clearance"))
from replay_pairs import fetch, read, replay_pairs, unpack_archive


def verify(root):
    players = replay_pairs(root, HERE, "racing-sustained-edge-trials")
    prior = HEALTH / "preserve-stripe-ticks"
    old_players = root / "earlier-players"
    old_players.mkdir()
    shutil.copytree(players / "release", old_players / "trial")
    subprocess.run(
        ["patch", "-p1", "-i", prior / "planner.patch"],
        cwd=old_players / "trial",
        check=True,
    )
    (old_players / "kit").symlink_to(players / "kit", target_is_directory=True)
    earlier = root / "earlier"
    downloads = []
    for g, rows in read(prior / "archives.json").items():
        dest = earlier / g
        dest.mkdir(parents=True)
        downloads.extend((dest, n, r) for n, r in rows.items())
    stock = root / "stock"
    stock.mkdir()
    public = read(HEALTH / "next-program-clearance/archives.json")["stock"]
    downloads.extend(
        (stock, n, public[n]) for n in ("blarglike", "cavebots", "asteroid_capitalist")
    )

    def restore(job):
        folder, n, asset = job
        archive = folder / (n + ".tar.zst")
        fetch(asset["url"], archive)
        unpack_archive(asset, archive, folder / n)
        archive.unlink()

    with ThreadPoolExecutor(3) as pool:
        list(pool.map(restore, downloads))
    hextris = root / "hextris.tar.zst"
    fetch(
        read(HEALTH.parent / "rotating-hexagon/thumbnail/archives.json")["assets"][
            "cameras"
        ]["url"],
        hextris,
    )
    for cmd in (
        [HERE / "registered_choices.py", earlier, players],
        [
            HEALTH / "keep-turn-direction/other_games.py",
            stock,
            hextris,
            players,
            "--study",
            HERE,
        ],
        [HERE / "contact_programs.py", earlier, old_players, "--historical"],
        [HERE / "contact_programs.py", root, players],
        [HEALTH / "turn-timing/reply_times.py", root, "--study", HERE],
        [HERE / "outcome.py", root, earlier],
        [HERE / "playfield_rejoin.py", root, earlier],
    ):
        subprocess.run([sys.executable, *cmd, "--check"], check=True)


if __name__ == "__main__":
    verify(Path(sys.argv[1]).resolve())
