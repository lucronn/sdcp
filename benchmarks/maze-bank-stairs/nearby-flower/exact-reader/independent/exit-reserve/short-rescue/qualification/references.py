"""Read the three original score pictures and replay the five productive rescue inputs."""
import gzip
from hashlib import sha256
import json
from pathlib import Path
import sys
import tarfile

from PIL import Image

HERE = Path(__file__).resolve().parent
BENCH = HERE.parents[6]
sys.path.insert(0, str(BENCH / "maze-exits"))
sys.path.insert(0, str(HERE.parent))
from maze_pixels import counters, printed_date, read_picture
import policy_rule

FOLDERS = {
    "april": BENCH / "maze-next-floor/april-control-repeat",
    "september": BENCH / "maze-next-floor/september-control-repeat",
    "july": BENCH / "maze-flower-response/july-control",
}


def observed_inputs(rows, reference):
    seen = {}
    for frame, row in rows.items():
        seen.setdefault(row["image_sha256"], []).append(frame)
    observations = []
    for case in reference["productive_inputs"]:
        frames = seen.get(case["picture"], [])
        actual = dict(reference_frame=case["frame"], matching_frames=frames)
        if frames:
            frame = min(frames, key=lambda f: abs(f - case["frame"]))
            row = rows[frame]
            actual.update(frame=frame, action=row["params"], same_arrow=row["params"].get("key") == case["recorded"])
            food = row["hud"]["nutrients"]
            for f in range(frame + 4, frame + case["food_frame"] - case["frame"] + 1, 4):
                later = rows.get(f)
                if not later or not later.get("hud"):
                    break
                ack = later["previous"]
                if not (ack.get("ok") and ack.get("tool") == rows[f-4]["tool"] and ack.get("frame") == f
                        and not any(ack.get(k) for k in ("notice", "error", "dropped", "replaced"))):
                    break
                hud = later["hud"]
                if hud["floor"] != row["hud"]["floor"] or hud["battery"] <= 0:
                    break
                if hud["nutrients"] > food:
                    actual["observed_food"] = dict(frame=f, before=food, after=hud["nutrients"])
                    break
        observations.append(actual)
    return observations


def check_board(label):
    folder = FOLDERS[label]
    game = json.loads(gzip.decompress((folder / "run.json.gz").read_bytes()))
    events = json.loads((BENCH / "maze-flower-rescue/results.json").read_bytes())["events"][label]
    identity = json.loads((BENCH / "maze-flower-rescue/identity.json").read_bytes())
    rows = {row["frame"]: row for row in game["turns"]}
    assert game["served"] == game["practice"]["notebook_sha256"] == identity["selected"]
    assert game["practice"]["source_sha256"] == identity["selected_agent"]
    opening = game["attempts"][0]["opening"]
    best = max((life["peak"] for life in game["attempts"] if life["peak"]), key=lambda p: p["score"])

    def picture(point):
        path = folder / "pictures" / (point["sha256"] + ".jpg")
        assert sha256(path.read_bytes()).hexdigest() == point["sha256"] == rows[point["frame"]]["image_sha256"]
        return path

    start = picture(opening)
    day = printed_date(start)
    assert day == game["practice"]["practice_date"]
    tiles, start_hud = read_picture(start)
    assert start_hud == {key: opening[key] for key in start_hud} and start_hud["floor"] == 1
    walls = "".join("#" if cell == "#" else "." for cell in tiles)
    with Image.open(picture(best)) as image:
        peak = counters(image.convert("RGB"))
    assert peak == rows[best["frame"]]["hud"]
    assert peak["score"] == best["score"] == max((row.get("hud") or {}).get("score", 0) for row in rows.values())
    productive = []
    for event in (e for e in events if e["outcome"] == "food"):
        frame, end = event["frame"], event["outcome_frame"]
        row = rows[frame]
        assert row["image_sha256"] == event["picture"] and row["hud"] == event["hud"]
        key = row["params"]["key"]
        assert key == event["key"] and row["tool"] == "press_key"
        for f in range(frame + 4, end + 1, 4):
            ack = rows[f]["previous"]
            assert ack["ok"] and ack["frame"] == f and ack["tool"] == rows[f-4]["tool"]
            assert not any(ack.get(k) for k in ("replaced", "error", "notice", "dropped"))
            assert rows[f]["hud"]["floor"] == row["hud"]["floor"] and rows[f]["hud"]["battery"] > 0
            assert (rows[f]["hud"]["nutrients"] > row["hud"]["nutrients"]) == (f == end)
        cells = list(row["maze_tiles"])
        wall_mask = tuple(c == "#" for c in cells)
        batteries = tuple(i for i, c in enumerate(cells) if c == "b")
        at, stairs, charge = cells.index("@"), cells.index(">"), row["hud"]["battery"]
        reserve, first, refill = policy_rule.dungeon_charge_plan(wall_mask, batteries, at, stairs, charge)
        assert reserve == event["current_best"] == 1 and first != key
        retained = policy_rule.viable_rescue_step(cells, wall_mask, batteries, at, stairs, charge,
                                                  reserve, first, key, catch_horizon=3 if refill is None else 2)
        assert retained == key
        proposal = policy_rule.rescue_flower(cells, at, stairs, charge, {}, minimum_chance=.55)
        productive.append(dict(frame=frame, picture=row["image_sha256"], recorded=key, exit=first,
                               exit_charge=reserve, guard_on_recorded_arrow=retained,
                               stateless_rescue_proposal=proposal, food_frame=end))
    return dict(date=day, historical_notebook=game["served"], opening=opening["sha256"],
                opening_walls_sha256=sha256(walls.encode()).hexdigest(), peak_picture=best["sha256"],
                peak=peak, productive_inputs=productive)


if __name__ == "__main__":
    reports = {label: check_board(label) for label in FOLDERS}
    assert sum(len(r["productive_inputs"]) for r in reports.values()) == 5
    with tarfile.open(HERE.parent / "july.tar.xz") as archive:
        july = {r["frame"]: r for r in map(json.loads, archive.extractfile("turns.jsonl"))}
        receipt = json.load(archive.extractfile("practice.json"))
        frozen = json.loads((HERE.parent / "identity.json").read_bytes())
        assert receipt["notebook_sha256"] == frozen["candidate"] and receipt["practice_date"] == reports["july"]["date"]
    reports["july"]["observed_in_frozen_game"] = observed_inputs(july, reports["july"])
    print(json.dumps(reports, indent=2))
