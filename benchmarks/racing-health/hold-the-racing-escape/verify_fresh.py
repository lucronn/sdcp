"""Restore each new-road pair into a temporary directory and rerun both independent audits."""

import sys
from argparse import ArgumentParser
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
from experiment import FRESH, HERE, read
from fresh_panel import groups, measure_pair, readers, summarize
from race_archives import unpack_archive


def verify(assets, root, kit):
    rows = {}
    used = set()
    manifest = read(HERE / "fresh-archives.json")
    args = readers(root, kit)
    expected = {
        (g, k + "-" + r)
        for r in FRESH
        for k in ("selected", "camera")
        for g in groups(k + "-" + r)
    }
    assert {(g, n) for g, v in manifest.items() for n in v} == expected
    for road in FRESH:
        with TemporaryDirectory(dir=root) as tmp:
            scratch = Path(tmp)
            for role in ("selected", "camera"):
                case = role + "-" + road
                for group in groups(case):
                    entry = manifest[group][case]
                    folder = scratch / group / case
                    folder.parent.mkdir(exist_ok=True)
                    unpack_archive(entry, assets / entry["asset"], folder)
                    pin = root / "pins" / (role + "-target")
                    for item in ("kit", "player"):
                        (folder / item).symlink_to(pin / item, target_is_directory=True)
                    before = read(folder / "player-audit.json")
                    subprocess.run(
                        [
                            sys.executable,
                            HERE / "experiment.py",
                            folder,
                            case,
                            "--audit",
                        ],
                        check=True,
                    )
                    assert before == read(folder / "player-audit.json")
            row, keys = measure_pair(scratch, road, *args)
            rows[road] = row
            used.update(keys)
        print("Reproduced", road, flush=True)
    assert used == set(args[1]) and summarize(rows) == read(HERE / "fresh.json")
    print("All eight fresh native pairs and the release decision reproduced.")


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for n in ("assets", "root", "kit"):
        cli.add_argument(n, type=Path)
    a = cli.parse_args()
    verify(a.assets.resolve(), a.root.resolve(), a.kit.resolve())
