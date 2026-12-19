"""Compare the first changed move with the selected notebook on the same April game."""

import gzip
from hashlib import sha256
import json
from pathlib import Path
from outcome import ARROWS, accepted, distance, flowers, read_picture, verify

HERE = Path(__file__).resolve().parent


def ledger(folder):
    with gzip.open(folder / "run.json.gz") as source:
        return json.load(source)


def check():
    folder = HERE / "first-turn"
    ids = json.loads((HERE / "identity.json").read_bytes())
    selected = ledger(HERE.parent / "maze-next-floor/april-control-repeat")
    candidate = ledger(folder)
    assert (
        selected["served"] == ids["selected"]
        and candidate["served"] == ids["candidate"]
    )
    base = {r["frame"]: r for r in selected["turns"]}
    trial = {r["frame"]: r for r in candidate["turns"]}
    [forecast] = verify(folder)
    frame = forecast["frame"]

    def action(row):
        return (row["tool"], row["params"])

    def same(stamp):
        a, b = base[stamp], trial[stamp]
        return a["image_sha256"] == b["image_sha256"] and action(a) == action(b)

    def picture(stamp):
        row = trial[stamp]
        path = folder / "pictures" / (row["image_sha256"] + ".jpg")
        assert sha256(path.read_bytes()).hexdigest() == row["image_sha256"]
        board, hud = read_picture(path)
        assert (board, hud) == (row["maze_tiles"], row["hud"])
        return board, hud

    assert list(trial) == list(range(4, candidate["through_frame"] + 1, 4))
    assert all(same(i) for i in trial if i < frame)
    assert base[frame]["image_sha256"] == trial[frame]["image_sha256"]
    assert base[frame]["params"]["key"] == forecast["ordinary"]
    assert trial[frame]["params"]["key"] == forecast["actual_arrow"]
    through = candidate["through_frame"]
    for rows in (base, trial):
        assert all(
            accepted(rows[i], rows[i - 4]) for i in range(frame + 4, through + 1, 4)
        )
    assert trial[frame + 8]["image_sha256"] != base[frame + 8]["image_sha256"]
    rejoined = next(i for i in range(frame + 8, through + 1, 4) if same(i))
    assert all(same(i) for i in range(rejoined, through + 1, 4))
    picture(rejoined)
    position = forecast["observed_flower"]
    for i in range(frame + 8, through + 1, 4):
        board, hud = picture(i)
        (following,) = [c for c in flowers(board) if distance(c, position) <= 1]
        if i > frame + 8:
            assert [c for c in flowers(previous) if distance(c, following) <= 1] == [
                position
            ]
        position = following
        player = board.index("@")
        key = trial[i]["params"].get("key")
        if i >= rejoined and key in ARROWS and player + ARROWS[key] == position:
            held, credited, gone = i + 4, i + 8, i + 12
            assert trial[held]["tool"] == "skip" and picture(held) == (board, hud)
            end, after = picture(credited)
            assert end.index("@") == player and after["floor"] == hud["floor"]
            assert (after["nutrients"], after["battery"]) == (
                hud["nutrients"] + 1,
                min(49, hud["battery"] + 10),
            )
            removed, _ = picture(gone)
            assert not [p for p in flowers(removed) if distance(p, position) <= 1]
            return dict(
                first_change=frame,
                matching_earlier_decisions=(frame - 4) // 4,
                selected_arrow=forecast["ordinary"],
                trial_arrow=forecast["actual_arrow"],
                next_flower={
                    "predicted": forecast["predicted_flower"],
                    "pictured": forecast["observed_flower"],
                },
                rejoined_frame=rejoined,
                seconds_to_rejoin=(rejoined - frame) / 20,
                shared_pickup_arrow_frame=i,
                shared_pickup_credit_frame=credited,
                seconds_from_first_change_to_credit=(credited - frame) / 20,
                nutrients=[hud["nutrients"], after["nutrients"]],
                charge=[hud["battery"], after["battery"]],
                flower_gone_frame=gone,
                equal_pictures_and_controls_through=through,
            )
        previous = board
    raise AssertionError("No shared pictured harvest in the exported window")


if __name__ == "__main__":
    print(json.dumps(check(), indent=2))
