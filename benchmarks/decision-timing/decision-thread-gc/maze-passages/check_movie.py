"""Bind the replay to its 45 original pictures and recompute the revealed movement rows."""

import gzip
import json
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory

from movie import cell_history

HERE = Path(__file__).resolve().parent


def check():
    with TemporaryDirectory() as work:
        layouts, snapshots = cell_history(Path(work))
    circuit = json.loads(
        gzip.decompress((HERE.parent / "linux/circuit.json.gz").read_bytes())
    )
    frames = {r["frame"]: r for r in circuit["games"]["blarglike"]["turns"]}
    sequence = []
    for frame, (layout, checked) in snapshots.items():
        sequence.append(
            [
                frame,
                frames[frame]["image_sha256"],
                layout,
                {key: sorted(value) for key, value in checked.items()},
            ]
        )
    assert [r[0] for r in sequence] == list(range(336, 513, 4))
    return dict(
        frames=len(sequence),
        first=sequence[0][0],
        last=sequence[-1][0],
        game_seconds_per_picture=0.2,
        final_hold_pictures=12,
        playing_seconds=(len(sequence) + 12) / 5,
        layout_sizes=[len(layout) for layout in layouts],
        requested_cells=[len(c) for c in sequence[-1][-1].values()],
        picture_and_cell_history_sha256=sha256(
            json.dumps(sequence, separators=(",", ":"), sort_keys=True).encode()
        ).hexdigest(),
        mp4_sha256=sha256((HERE / "movement-queries.mp4").read_bytes()).hexdigest(),
    )


if __name__ == "__main__":
    print(json.dumps(check(), indent=2))
