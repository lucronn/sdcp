"""Check where a nearest-battery rule would change the first eligible move on a floor."""
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import tarfile

HERE = Path(__file__).resolve().parent
STAIRS = HERE.parents[2]
RESERVES = run_path(str(STAIRS.parent / "maze-reserves/current-april/verify.py"))
ARCHIVES = (
    *(HERE / "mac" / f"{day}-{role}.tar.xz" for day in ("november", "june") for role in ("selected", "trial")),
    *(STAIRS / f"{name}.tar.xz" for name in ("mac-april", "mac-april-last-charge", "july", "july-last-charge")),
    *(STAIRS / "qualification/mac" / f"{day}-{role}.tar.xz"
      for day in ("october", "february") for role in ("selected", "trial")),
)


def battery_direction(row, following):
    board = RESERVES["board"](row)
    key = row.get("key")
    if not board or "b" not in board or row.get("tool") != "press_key" or key not in RESERVES["ARROWS"]:
        return None
    charge = row["hud"].get("battery")
    if type(charge) is not int or not 1 <= charge <= 12:
        return None
    ack = following["previous"]
    if not (following["frame"] == row["frame"] + row["grid_frames"]
            and ack.get("frame") == following["frame"] and ack.get("ok") is True
            and ack.get("tool") == row["tool"] and not any(ack.get(k) for k in ("error", "dropped", "notice", "replaced"))):
        return None
    distances = RESERVES["walking_distances"]
    before = distances(board)["battery"]
    if before is None or before > min(4, charge) or RESERVES["available"](board.replace("f", "."), charge) >= 0:
        return None
    player = board.index("@")
    target = player + RESERVES["ARROWS"][key]
    width = RESERVES["WIDTH"]
    if not (0 <= target < len(board) and abs(target % width - player % width) <= 1 and board[target] in ".fb"):
        return None
    moved = list(board)
    moved[player], moved[target] = ".", "@"
    after = 0 if board[target] == "b" else distances("".join(moved))["battery"]
    assert after is not None
    return before, after


def outcome(floor, frame, later, life, transitions):
    good = [r for r in later if r.get("hud") and r["hud"]["score"] == r["hud"]["floor"] * r["hud"]["nutrients"]]
    first = next((r for r in good if r["hud"]["floor"] > floor), None)
    if first is not None:
        assert first["hud"]["floor"] == floor + 1
        assert any(r["frame"] > first["frame"] and r["hud"]["floor"] == floor + 1 for r in good)
        crossing = next(t for t in transitions if t["old_floor"] == floor and t["new_floor"] == floor + 1
                        and frame <= t["last_old_frame"] < t["first_new_frame"] <= first["frame"])
        return dict(status="crossed", first_new_frame=crossing["first_new_frame"], next_floor=floor + 1)
    empty = life["depletion"]
    if empty:
        assert empty["floor"] == floor and empty["battery"] == 0 and empty["frame"] == later[-1]["frame"]
        return dict(status="depleted", frame=empty["frame"])
    assert good and good[-1]["hud"]["floor"] == floor
    return dict(status="time limit", frame=good[-1]["frame"])


def next_three_arrows(rows):
    first = rows[0]
    heading_count = 0
    first_gain = None
    for i, row in enumerate(rows):
        hud = row.get("hud")
        if not hud or hud["floor"] != first["hud"]["floor"] or hud["battery"] == 0:
            break
        assert hud["score"] == hud["floor"] * hud["nutrients"]
        if first_gain is None and hud["nutrients"] > first["hud"]["nutrients"]:
            first_gain = dict(frame=row["frame"], arrows=heading_count,
                              seconds=round(row["seconds"] - first["seconds"], 1))
        if row.get("key") not in RESERVES["ARROWS"]:
            continue
        if heading_count == 3:
            board = RESERVES["board"](row)
            assert board
            return dict(first_nutrient_gain=first_gain, fourth_arrow_frame=row["frame"],
                        nutrients_gained=hud["nutrients"] - first["hud"]["nutrients"],
                        remaining_charge=hud["battery"],
                        battery_distance=RESERVES["walking_distances"](board)["battery"])
        if i + 1 == len(rows):
            break
        following = rows[i + 1]
        assert following["frame"] == row["frame"] + row["grid_frames"] and RESERVES["accepted"](following, row)
        heading_count += 1
    return dict(first_nutrient_gain=first_gain, fourth_arrow_frame=None)


def record(path):
    with tarfile.open(path) as tape:
        practice = json.load(tape.extractfile("practice.json"))
        rows = list(map(json.loads, tape.extractfile("turns.jsonl")))
    assert practice["game"] == "blarglike" and practice["steps"] == len(rows)
    assert practice["game_s"] == 600 and practice["agent_errors"] == practice["refused"] == practice["dropped"] == 0
    cases = []
    for life in practice["maze_attempts"]:
        start = life["opening"]["frame"]
        end = (life["depletion"] or {}).get("frame", rows[-1]["frame"])
        sequence = [row for row in rows if start <= row["frame"] <= end]
        seen = set()
        for i, (row, following) in enumerate(zip(sequence, sequence[1:])):
            floor = (row.get("hud") or {}).get("floor")
            if floor is None or floor in seen:
                continue
            distances = battery_direction(row, following)
            if distances is None:
                continue
            seen.add(floor)
            before, after = distances
            case = dict(life=life["ordinal"], floor=floor, frame=row["frame"], arrow=row["key"],
                        picture_sha256=row["image_sha256"], charge=row["hud"]["battery"],
                        before=before, after=after, toward=after < before,
                        outcome=outcome(floor, row["frame"], sequence[i+1:], life, practice["floor_transitions"]))
            if not case["toward"]:
                case["next_three_arrows"] = next_three_arrows(sequence[i:])
            cases.append(case)
    return dict(archive_sha256=sha256(path.read_bytes()).hexdigest(), date=practice["practice_date"], cases=cases)


def verify():
    games = {str(path.relative_to(STAIRS)): record(path) for path in ARCHIVES}
    other = {}
    for game in games.values():
        for case in game["cases"]:
            if case["toward"]:
                continue
            key = (case["picture_sha256"], case["arrow"])
            other.setdefault(key, set()).add(case["outcome"]["status"])
    return dict(games=games, distinct_other_moves=len(other),
                distinct_other_moves_followed_by_crossing=sum("crossed" in endings for endings in other.values()),
                distinct_other_moves_followed_by_depletion=sum("depleted" in endings for endings in other.values()))


if __name__ == "__main__":
    print(json.dumps(verify(), indent=2))
