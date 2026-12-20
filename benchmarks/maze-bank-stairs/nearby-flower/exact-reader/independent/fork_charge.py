"""Re-read each first shared move split and its reachable stationary battery reserve."""
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from runpy import run_path
import tarfile

HERE = Path(__file__).resolve().parent
RESERVES = run_path(str(HERE.parents[3] / "maze-reserves/current-april/verify.py"))


def inspect(label):
    pair = json.loads((HERE / f"{label}.json").read_bytes())
    fork = pair["comparison"]["first_changed_reply_on_shared_picture"]
    frame = fork["frame"]
    second = "selected" if pair["first"] == "candidate" else "trial"
    with tarfile.open(HERE / "mac" / f"{label}-{second}.tar.xz") as tape:
        jpeg = tape.extractfile(f"fork-{frame}.jpg").read()
    assert sha256(jpeg).hexdigest() == fork["jpeg_sha256"]
    board, hud = RESERVES["read_picture"](BytesIO(jpeg))
    assert hud == fork["reread_hud"] and fork["pictured_board_agrees"]
    static = board.replace("f", ".")
    available = RESERVES["first_moves"](static, hud["battery"])
    moves = {}
    for role, tag in (("selected", "selected"), ("candidate", "trial")):
        with tarfile.open(HERE / "mac" / f"{label}-{tag}.tar.xz") as tape:
            rows = list(map(json.loads, tape.extractfile("turns.jsonl")))
        i = next(i for i, row in enumerate(rows) if row["frame"] == frame)
        issued, following = rows[i:i + 2]
        assert issued["maze_tiles"] == board and issued["image_sha256"] == fork["jpeg_sha256"]
        assert issued["tool"] == "press_key" and RESERVES["accepted"](following, issued)
        assert [issued["tool"], issued["params"]] == fork["actions"][role]["action"]
        key = issued["params"]["key"]
        moves[role] = dict(arrow=key, best_charge_at_stairs=available[key])
    return dict(frame=frame, jpeg_sha256=fork["jpeg_sha256"], pictured=hud,
                initial_best_charge=RESERVES["available"](static, hud["battery"]), choices=moves)


if __name__ == "__main__":
    print(json.dumps({label: inspect(label) for label in ("november", "june")}, indent=2))
