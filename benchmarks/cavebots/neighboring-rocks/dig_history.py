"""Re-run the old and new practice readbacks and independently check every new dig."""

import argparse
import json
import sys
from functools import lru_cache
from hashlib import sha256
from io import BytesIO
from pathlib import Path

from PIL import Image

from survey import applied, cave_ink, cave_rock, CAVE_BLOCK_PROBES, grid_kind, readers


def compare(run, project, *, updated=False):
    sys.path.insert(0, str(project))
    from cave_excavation import DigReadback

    rows = [
        json.loads(line) for line in (run / "turns.jsonl").read_bytes().splitlines()
    ]
    packets = json.loads((run / "pictures.json").read_bytes())
    assert len(rows) == len(packets)
    old, new = DigReadback(), DigReadback()
    previous, changed = {}, {}
    index = {}

    @lru_cache(maxsize=32)
    def jpeg(key):
        raw = (run / "pictures" / (key + ".jpg")).read_bytes()
        assert sha256(raw).hexdigest() == key
        return raw

    for r, p in zip(rows, packets, strict=True):
        frame, when = r["frame"], r["seconds"]
        assert (frame, when, r["image_sha256"]) == (
            p["frame"],
            p["seconds"],
            p["image"],
        )
        for ts, key in p["recent"]:
            f = round(ts * 20)
            assert abs(ts * 20 - f) < 1e-5 and index.setdefault(f, key) == key
        assert index[frame] == p["image"]
        packet = dict(
            image=jpeg(p["image"]),
            elapsed_s=when,
            frame=frame,
            last_action=r["previous"],
            fps=r["fps"],
            grid_frames=r["grid_frames"],
            held=p["held"],
        )
        reply = dict(tool=r["tool"], params=r["params"])
        before = old.observe(packet, reply, r.get("cave_scene"))
        packet["frames"] = [(ts, jpeg(key)) for ts, key in p["recent"][-2:]]
        after = new.observe(packet, reply, r.get("cave_scene"))
        logged = after if updated else before
        for field in ("dig_click", "dig_outcome"):
            actual = dict(r.get(field) or {})
            actual.pop("image", None)
            assert actual == json.loads(json.dumps(logged.get(field) or {})), (
                frame,
                field,
            )
        for reading, bucket in ((before, previous), (after, changed)):
            v = reading.get("dig_outcome", {})
            if v.get("outcome") == "excavated":
                bucket[v["click_frame"]] = dict(v, reported_at=frame)
    assert previous.keys() <= changed.keys()
    stone_reader = readers()[1]
    by_frame = {r["frame"]: i for i, r in enumerate(rows)}

    def read_picture(f, point):
        key = index[f]
        with Image.open(BytesIO(jpeg(key))) as source:
            assert source.size == (1600, 900)
            source.draft("RGB", (480, 270))
            view = source.convert("RGB").resize((960, 540), Image.Resampling.BILINEAR)
        kind, _ = grid_kind(view, point)
        x, y = point
        votes = [
            cave_rock(view.getpixel((x + dx, y + dy))) for dx, dy in CAVE_BLOCK_PROBES
        ]
        stone = stone_reader(cave_ink(view.crop((749, 498, 829, 526))), 0)
        return {"frame": f, "image": key, "kind": kind, "votes": votes, "stone": stone}

    verified = []
    for start in sorted(changed.keys() - previous.keys()):
        witness = changed[start]
        i, j = by_frame[start], by_frame[witness["reported_at"]]
        applied_frame = rows[i + 1]["previous"]["run_frame"]
        assert all(applied(rows[k - 1], rows[k]) for k in range(i + 1, j + 1))
        assert all(row["tool"] == "skip" for row in rows[i + 1 : j])
        assert all(row.get("cave_scene") == "battle" for row in rows[i : j + 1])
        point = witness["point"]
        pointer = [round(c * 5 / 3) for c in point]
        assert [rows[i]["params"][k] for k in ("x", "y")] == pointer
        assert all(p["held"].get("pointer") == pointer for p in packets[i + 1 : j + 1])
        f, a, b = [p["frame"] for p in witness["pictures"]]
        assert f == start < applied_frame < a == b - 1 and b == witness["reported_at"]
        readings = [read_picture(k, point) for k in (f, a, b)]
        assert all(
            r["image"] == w["sha256"] and r["stone"] == w["stone"]
            for r, w in zip(readings, witness["pictures"], strict=True)
        )
        kind = readings[0]["kind"]
        assert kind == witness["kind"] and readings[0]["votes"].count(kind) >= 3
        assert all(
            r["kind"] != kind
            and r["votes"].count(kind) < 3
            and r["stone"] > readings[0]["stone"]
            for r in readings[1:]
        )
        verified.append(dict(point=point, applied=applied_frame, pictures=readings))
    return dict(
        decisions=len(rows),
        original=sorted(previous),
        updated=sorted(changed),
        newly_confirmed=verified,
        old_summary=old.summary(),
        new_summary=new.summary(),
    )


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("run", type=Path)
    cli.add_argument("project", type=lambda path: Path(path).resolve())
    cli.add_argument(
        "--updated",
        action="store_true",
        help="Check a live run recorded by the new observer",
    )
    print(json.dumps(compare(**vars(cli.parse_args())), indent=2))
