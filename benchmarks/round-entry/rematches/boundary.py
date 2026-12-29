"""Check the change of match on the recorded pictures, outside the player."""
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import tarfile

from PIL import Image, ImageStat


def read(path):
    return json.loads(path.read_bytes())


def packets(recording, earlier):
    # These measurements describe one recorded game. The player receives
    # neither this calibration nor the scores or the names of these files.
    cards = read(recording / "results.json")["games"]["columns"]["players"]
    files, images = {}, {}
    names = {}
    for role in ("reference", "trial"):
        for key in ("turns.jsonl", "pictures.json"):
            names[f"pairs/columns-{role}/{key}"] = (role, key)
    for root in (earlier, recording):
        with tarfile.open(root / "cameras/columns.tar.xz", "r:xz") as archive:
            for item in archive:
                if item.name.endswith(".jpg"):
                    raw = archive.extractfile(item).read()
                    key = sha256(raw).hexdigest()
                    assert Path(item.name).name == key + ".jpg"
                    images[key] = raw
                elif root == recording and item.name in names:
                    role, key = names[item.name]
                    raw = archive.extractfile(item).read()
                    assert sha256(raw).hexdigest() == cards[role]["evidence"][key]
                    assert (role, key) not in files
                    files[role, key] = raw
    actions, cameras = {}, {}
    for role in ("reference", "trial"):
        actions[role] = {r["frame"]: r for r in map(json.loads, files[role, "turns.jsonl"].splitlines())}
        cameras[role] = {r["frame"]: r for r in json.loads(files[role, "pictures.json"])}
        assert list(actions[role]) == list(cameras[role]) == list(range(4, 597, 4))
        for f, row in cameras[role].items():
            assert row["image"] == actions[role][f]["image_sha256"] == row["recent"][-1][1]
            assert [round(t * 20) for t, _ in row["recent"]] == list(range(f-3, f+1))
            assert all(pin in images for _, pin in row["recent"])
    return actions, cameras, images, cards


def board(jpeg):
    # Sample the center of every well on the full-size scoring camera.
    colors = {".": (60, 119, 99), "O": (255, 169, 48), "P": (165, 104, 230), "*": (255, 237, 193)}
    with Image.open(BytesIO(jpeg)) as pic:
        assert pic.size == (640, 400)
        rows = []
        for y in range(84, 335, 50):
            line = ""
            for x in range(291, 592, 50):
                rgb = ImageStat.Stat(pic.crop((x-6, y-6, x+7, y+7))).median
                found = [symbol for symbol, center in colors.items()
                         if max(abs(a - b) for a, b in zip(rgb, center)) <= 32]
                assert len(found) == 1, (x, y, rgb)
                line += found[0]
            rows.append(line)
    return rows


def compare(recording, earlier):
    actions, cameras, images, cards = packets(recording, earlier)
    old, current = actions["reference"], actions["trial"]
    differences = [f for f in current if any(old[f][k] != current[f][k] for k in ("tool", "params"))]
    first = differences[0] if differences else None
    events = cards["trial"]["events"]
    result = dict(changed=first, score=len(events), verified=False)
    if first is None or len(events) < 7:
        return result
    for f in range(4, first + 1, 4):
        assert cameras["trial"][f]["recent"] == cameras["reference"][f]["recent"]
    assert old[first]["tool"] == "skip" and current[first]["tool"] == "click"
    assert all(old[f]["tool"] == "skip" for f in range(first, 597, 4))

    def stable(frame):
        return len({pin for _, pin in cameras["trial"][frame]["recent"]}) == 1

    def sample(frame):
        pin = views[frame]["image"]
        return dict(frame=frame, seconds=frame/20, jpeg=pin, board=board(images[pin]))

    views = cameras["trial"]
    sixth, seventh = events[5:7]
    assert sixth["frame"] < first - 4 and seventh["request"] == first
    settled = next(f for f in views if sixth["frame"] <= f < first-4 and stable(f))
    final = sample(settled)
    assert any("****" in row for row in final["board"])
    assert sum(row.count("*") for row in final["board"]) == 4
    assert all(stable(f) for f in (first-4, first)) and views[first-4]["image"] == views[first]["image"]
    clears = [sample(f) for f in (first-4, first)]
    assert all(view["board"] == ["." * 7] * 6 for view in clears)
    assert all(views[f]["held"]["buttons"] == views[f]["held"]["keys"] == [] for f in (first-4, first))
    ack = current[first+4]["previous"]
    assert ack["ok"] and ack["tool"] == "click" and ack["frame"] == first+4
    assert first < ack["run_frame"] <= ack["received_frame"] <= ack["frame"]
    target = current[first]["params"]
    assert views[first+4]["held"]["pointer"] == [target["x"], target["y"]]
    assert seventh["receipt"] == first+4 <= seventh["frame"]
    photo = {round(t*20): pin for row in views.values() for t, pin in row["recent"]}
    pin = photo[seventh["frame"]]
    dropped = board(images[pin])
    column = round((target["x"] - 291) / 50)
    assert 0 <= column < 7 and abs(target["x"] - 291 - column * 50) <= 20
    assert dropped[-1][column] == "O"
    assert sum(row.count("O") for row in dropped) == 1
    # The referee caps placements at eight. Count further match changes
    # separately using the visible four, two cleared views and a new click.
    restarts = []
    won = None
    for frame, action in current.items():
        if frame < settled or not stable(frame):
            continue
        view = sample(frame)
        if view["board"] == final["board"] and won is None:
            won = view
        if won is None or action["tool"] != "click":
            continue
        assert view["board"] == clears[0]["board"] and action["params"] == target
        assert stable(frame-4) and views[frame-4]["image"] == view["jpeg"]
        receipt = current[frame+4]["previous"]
        assert receipt["ok"] and receipt["tool"] == "click" and receipt["frame"] == frame+4
        assert frame < receipt["run_frame"] <= receipt["received_frame"] <= receipt["frame"]
        restarts.append(dict(win=won["frame"], win_jpeg=won["jpeg"], empty_jpeg=view["jpeg"],
                             clear=[frame-4, frame], click=frame, receipt=frame+4))
        won = None
    assert restarts[0]["click"] == first
    result.update(verified=True, win=final, clear=clears, target=target,
                  restarts=restarts,
                  receipt=first+4, seventh=dict(frame=seventh["frame"], jpeg=pin, board=dropped),
                  delivery_ms=(seventh["frame"] - first) * 50,
                  last_point=events[-1]["frame"], relay_ms=current[first]["relay_ms"])
    return result
