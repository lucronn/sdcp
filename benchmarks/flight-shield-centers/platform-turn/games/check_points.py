"""Replay both frozen notebooks on pretrial pictures and check every pointer decision."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys
import tarfile
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from localization import STUDY, centers, density_map, playback


def replay(archive, parent, candidate):
    base, trial = parent.Agent(), candidate.Agent()
    changed_keys = 0
    with TemporaryDirectory() as folder, tarfile.open(archive, "r:gz") as bundle:
        root = Path(folder)
        bundle.extractall(root, filter="data")
        case = root / "cases/holdout-b-parent"
        receipt = json.loads((case / "practice.json").read_bytes())
        assert receipt["practice_seed_salt"] == "shield-centers-holdout-b"
        rows = list(map(json.loads, (case / "turns.jsonl").read_text().splitlines()))
        assert len(rows) == receipt["steps"] == 449
        for i, row in enumerate(rows):
            key = row["image_sha256"]
            data = (root / "pictures" / (key + ".jpg")).read_bytes()
            assert len(data) == row["image_bytes"] and sha256(data).hexdigest() == key
            board, _ = parent.game_frame(data)
            density, white = density_map(parent, board)
            raw, nav = centers(density)
            assert raw == parent.player_ship(*board.split(), white)
            assert (raw, nav) == candidate.ship_centers(*board.split(), white)
            consecutive = (
                i > 0 and 0.15 <= row["seconds"] - rows[i - 1]["seconds"] <= 0.25
            )
            a, b = (
                player.choose(
                    data, {"game_id": "asteroid_capitalist"}, consecutive=consecutive
                )
                for player in (base, trial)
            )
            assert (a.reason, a.point) == (b.reason, b.point)
            assert base.last_ship == trial.last_ship
            changed_keys += a.keys != b.keys
    return dict(
        original_pictures=len(rows),
        unchanged_pointer_choices=len(rows),
        reproduced_position_pairs=len(rows),
        changed_steering=changed_keys,
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mac", type=Path)
    parser.add_argument("linux", type=Path)
    args = parser.parse_args()
    frozen = json.loads((HERE / "freeze.json").read_bytes())
    books = {
        "parent": STUDY.parent / "flood-input-recovery/startup/candidate.ipynb",
        "candidate": HERE / "candidate.ipynb",
    }
    with playback.players(books, frozen) as players:
        results = {
            host: replay(archive, players["parent"], players["candidate"])
            for host, archive in (("mac", args.mac), ("linux", args.linux))
        }
    assert results == json.loads((HERE / "fixed-pictures.json").read_bytes())
    print(json.dumps(results, indent=2))
