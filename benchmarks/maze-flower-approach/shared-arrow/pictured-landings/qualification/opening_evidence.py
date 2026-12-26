"""Verify an opening that finishes drawing between the first arrow and its pictured landing."""

from contextlib import closing
from hashlib import sha256


def opening_after_first_arrow(folder, rows):
    from agent import DUNGEON_WIDTH, DUNGEON_HEIGHT, dungeon_scene
    from camera_stream import frames
    from dungeon_movement import pictured_hud
    from practice_notebook import pictured_daily_date

    directions = {"ArrowDown": (0, 1), "ArrowUp": (0, -1), "ArrowLeft": (-1, 0), "ArrowRight": (1, 0)}
    index = next(
        (
            i
            for i, row in enumerate(rows)
            if row["tool"] != "skip" and (row["tool"], row["params"]) != ("press_key", {"key": "Space"})
        ),
        None,
    )
    if index is None or index + 2 >= len(rows):
        return None
    first, still, moved = rows[index : index + 3]
    key = first["params"].get("key")
    if (
        first["tool"] != "press_key"
        or key not in directions
        or still["tool"] != "skip"
        or moved["seconds"] > 12
    ):
        return None
    prefix = rows[: index + 3]
    if [r["frame"] for r in prefix] != list(range(4, moved["frame"] + 1, 4)):
        return None
    for sent, seen in ((first, still), (still, moved)):
        ack = seen["previous"]
        if not (
            ack.get("ok") is True
            and ack.get("tool") == sent["tool"]
            and ack.get("frame") == seen["frame"]
            and sent["frame"] < ack["run_frame"] <= ack["received_frame"] <= seen["frame"]
            and not any(ack.get(k) for k in ("error", "notice", "dropped", "replaced"))
        ):
            return None
    pictures = []
    opening_digest = sha256()
    with closing(frames(folder / "decisions.zst", rows)) as camera:
        for row, jpeg in camera:
            if row["frame"] <= still["frame"]:
                opening_digest.update(row["frame"].to_bytes(4, "big") + sha256(jpeg).digest())
            if row["frame"] >= first["frame"]:
                pictures.append(jpeg)
            if row["frame"] == moved["frame"]:
                break
    scenes = [dungeon_scene(jpeg)[0] for jpeg in pictures]
    if any(scene.count("@") != 1 or scene.count(">") != 1 for scene in scenes):
        return None
    if not (scenes[0].index("@") == scenes[1].index("@") and len({s.index(">") for s in scenes}) == 1):
        return None
    start, end = (s.index("@") for s in scenes[1:])
    y, x = divmod(start, DUNGEON_WIDTH)
    dx, dy = directions[key]
    if divmod(end, DUNGEON_WIDTH) != (y + dy, x + dx):
        return None
    a, b, c = (pictured_hud(jpeg) for jpeg in pictures)
    if not (
        a == b
        and (b.get("floor"), b.get("battery"), b.get("nutrients")) == (1, 50, 1)
        and b.get("score") in (0, 1)
        and (c.get("floor"), c.get("battery"), c.get("nutrients"), c.get("score")) == (1, 49, 1, 1)
    ):
        return None
    walls = ["".join("#" if tile == "#" else "." for tile in s) for s in scenes[1:]]
    days = [pictured_daily_date(jpeg) for jpeg in pictures[1:]]
    if walls[0] != walls[1] or days[0] is None or days[0] != days[1]:
        return None
    return {
        "columns": DUNGEON_WIDTH,
        "rows": DUNGEON_HEIGHT,
        "walls": walls[0],
        "grid_frames": 4,
        "frames": [still["frame"], moved["frame"]],
        "images": [still["image_sha256"], moved["image_sha256"]],
        "pictured_date": days[0],
        "method": "first_arrow_landing",
        "prefix_through_opening": opening_digest.hexdigest(),
        "opening_prefix_frames": index + 2,
        "first_arrow": {"frame": first["frame"], "key": key, "start": start, "end": end},
    }
