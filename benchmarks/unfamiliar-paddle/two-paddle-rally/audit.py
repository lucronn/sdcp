"""Read the original game pixels independently of the participant."""
from collections import Counter
from functools import lru_cache
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys
import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from referee import locate_cloud, longest


def read(path):
    return json.loads(path.read_bytes())


def observations(raw, viewport, *, dark_ink=False):
    with Image.open(BytesIO(raw)) as photo:
        assert photo.size == viewport
        # The upstream game centers a fixed-size playing surface in the browser.
        dx, dy = (viewport[0]-800)//2, (viewport[1]-600)//2
        field = np.asarray(photo.convert("RGB").crop((dx, dy, dx+800, dy+600)))
    ink = field.max(axis=2) < 20 if dark_ink else field.min(axis=2) > 235
    sides = {}
    for side, view in (("right", ink), ("left", ink[:, ::-1])):
        guard = longest(view[:, 736])
        assert guard is not None and 67 <= guard[1] - guard[0] <= 89
        ball = locate_cloud(view[:, 530:730], 530, 0, 7, 11, 19)
        passed = locate_cloud(view[:, 748:795], 748, 0, 7, 11, 19) is not None
        sides[side] = (guard, ball, passed)
    return sides


def events(frames, side):
    """Five visible positions around a reversal, or a ball pictured past the paddle."""
    result, track = [], []
    last_pass = False
    for t, key, readings in frames:
        guard, ball, passed = readings[side]
        if passed and not last_pass:
            result.append(dict(kind="pass", side=side, t=t, pictures=[key]))
        last_pass = passed
        if ball is None:
            track.clear()
            continue
        if track and ball == track[-1][2]:
            if t-track[-1][0] > .16:
                track.clear()
            else:
                continue
        track.append((t, key, ball, guard))
        if len(track) < 5:
            continue
        track = track[-6:]
        # At the paddle face the ball can slide for one frame before moving away.
        rows = track[-5:]
        if len(track) == 6 and track[2][2][0] == track[3][2][0]:
            rows = track
        a, b, c, d, e = rows[0], rows[1], rows[2], rows[-2], rows[-1]
        if any(v[0] - u[0] > .16 for u, v in zip(rows, rows[1:])):
            continue
        xs = [v[2][0] for v in (a,b,c,d,e)]
        if not (xs[0] < xs[1] < xs[2] > xs[3] > xs[4]):
            continue
        if not -3 <= 730 - 7.5 - xs[2] <= xs[2]-xs[1]+3:
            continue
        y = c[2][1]
        if not c[3][0]-7.5 <= y <= c[3][1]+7.5:
            continue
        if result and result[-1]["kind"] == "return" and c[0]-result[-1]["t"] < .25:
            continue
        result.append(dict(kind="return", side=side, t=c[0], guard=c[3], centers=[v[2] for v in rows],
                           pictures=[v[1] for v in rows]))
    return result


def score(folder, expected_pin, *, dark_ink=False):
    practice = read(folder/"practice.json")
    official, = read(folder/"gga_run_details.json")["per_game_results"]
    packets = read(folder/"pictures.json")
    moves = [json.loads(row) for row in (folder/"turns.jsonl").read_bytes().splitlines()]
    assert official["status"] == "ok" and not official["action_errors"] and not practice["agent_errors"]
    assert practice["notebook_sha256"] == expected_pin and practice["game_s"] == 60
    assert len(packets) == len(moves) == official["cadence_stats"]["replies"]
    times = {}
    opening = packets[0]["info"]
    assert not {"game_id","title","genre"}.intersection(opening)
    size = opening["width"], opening["height"]
    for packet, move in zip(packets, moves, strict=True):
        assert packet["frame"] == move["frame"] and packet["image"] == move["image_sha256"]
        for t, key in packet["recent"]:
            assert times.setdefault(t, key) == key
    @lru_cache(maxsize=96)
    def decode(key):
        data = (folder/"pictures"/(key+".jpg")).read_bytes()
        assert sha256(data).hexdigest() == key
        return observations(data, size, dark_ink=dark_ink)
    ordered = [(t,k,decode(k)) for t,k in sorted(times.items())]
    complete = (list(sorted(times)) == [i/20 for i in range(1,1197)] and
                [m["frame"] for m in moves] == list(range(4,1200,4)))
    marks = sorted(events(ordered,"left") + events(ordered,"right"),key=lambda e:e["t"])
    longest_rally, rally, previous = 0, 0, None
    for mark in marks:
        if mark["kind"] == "pass":
            rally, previous = 0, None
        else:
            rally = rally+1 if mark["side"] != previous else 1
            longest_rally, previous = max(rally,longest_rally), mark["side"]
    return dict(notebook=expected_pin, seed=practice["seed"], viewport=size, opening=packets[0]["recent"],
                replies=len(moves), photos=len(times), complete=complete, longest=longest_rally,
                returns=sum(m["kind"]=="return" for m in marks), passes=sum(m["kind"]=="pass" for m in marks),
                keys=dict(Counter(k for m in moves for k in m["params"].get("keys",[]))), events=marks)


def run(root):
    pins = read(HERE/"pins.json")
    results = {}
    for name in ("standard", "wide"):
        pair = {role:score(root/(name+"-"+role), pins[role]) for role in ("parent","trial")}
        a,b = pair.values()
        assert a["seed"] == b["seed"] and a["opening"] == b["opening"]
        passed = all(x["complete"] for x in (a,b)) and b["longest"] >= max(4,a["longest"]+1)
        results[name] = dict(**pair, passed=passed)
    return results


if __name__ == "__main__":
    result = run(Path(sys.argv[1]))
    Path(sys.argv[2]).write_text(json.dumps(result,indent=2)+"\n")
