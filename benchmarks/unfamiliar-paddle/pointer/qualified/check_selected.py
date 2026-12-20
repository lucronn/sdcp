"""Recheck gameplay served through each host's selected registry link."""
from pathlib import Path
import json
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from measure import digits, linux_digits, measure


def check(host, study):
    ids = json.loads((study / "identity.json").read_bytes())
    folder = study / host
    snapshot = json.loads((folder / "selected.json").read_bytes())
    assert snapshot["current"] == snapshot["rebuilt"] == ids["candidate"] and snapshot["prior"] == ids["parent"]
    assert snapshot["receipt"]["host"] == host and snapshot["receipt"]["notebook"] == ids["candidate"]
    labels = linux_digits() if host == "linux" else digits()
    original, frames, moves = measure(folder / "trial-mouse.tar.xz", "mouse", "trial", labels, ids)
    row, selected_frames, selected_moves = measure(folder / "selected.tar.xz", "mouse", "trial", labels, ids)
    assert frames == selected_frames and moves == selected_moves and original["opening"] == row["opening"]
    assert row["turns"] == 149 and row["lives_read"] == 596 and row["returns"] == [20.6] and row["clears"] == [26.8]
    assert not any(row[k] for k in ("lost", "dropped", "refused", "replaced"))
    return dict(notebook=snapshot["current"], prior=snapshot["prior"], turns=len(moves), matched_pictures=len(frames),
                moves=row["tools"]["move"], return_s=row["returns"][0], clear_s=row["clears"][0])


if __name__ == "__main__":
    study = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE
    print(json.dumps({host:check(host, study) for host in ("mac","linux")},indent=2))
