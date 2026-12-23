"""Read native racing camera frames, clear gauges and affected life endpoints."""

from hashlib import sha256
from statistics import median

from score import parsed
from probe_results import timeline


def picture(race, key, agent):
    data = (race / "pictures" / (key + ".jpg")).read_bytes()
    assert sha256(data).hexdigest() == key
    return agent.track_image(data)


def window(race, target, agent, reader, *, last_frame=None):
    images = timeline(parsed(race, "packets.jsonl"))
    result = {}
    end = target["effect"] + 40 if last_frame is None else last_frame
    for frame in range(target["frame"] - 4, end + 1):
        key = images.get(frame)
        if not key:
            continue
        board = picture(race, key, agent)
        scene, points = reader(board)
        sample = {"image": key, "scene": scene, "score": points}
        if scene == "racing":
            c = agent.race_colors(board)
            car = agent.track_player(c.car, c.filled)
            if car:
                x, y, _ = car
                filled = int(
                    median(
                        sum(
                            bool(c.filled.getpixel((cx, cy)))
                            for cy in range(max(0, y - 8), min(256, y + 8))
                        )
                        for cx in range(max(0, x - 2), min(256, x + 3))
                    )
                )
                inner = (x - 8, y - 8, x + 8, y + 8)
                pad = (x - 12, y - 12, x + 12, y + 12)
                fully_pictured = min(pad[:2]) >= 0 and max(pad[2:]) <= 256
                sample.update(
                    car=[x, y],
                    filled_rows=filled,
                    orange_pixels=c.hazards.crop(inner).histogram()[255],
                    clear=fully_pictured and c.hazards.crop(pad).getbbox() is None,
                )
        result[str(frame)] = sample
    return result


def clear_gauge(windows, start):
    limit = min(max(map(int, rows)) for rows in windows.values())
    for t in range(start, limit - 1):
        if all(
            all(rows.get(str(k), {}).get("clear", False) for k in range(t, t + 3))
            for rows in windows.values()
        ):
            return {
                "frame": t,
                "filled_rows": {
                    name: [rows[str(k)]["filled_rows"] for k in range(t, t + 3)]
                    for name, rows in windows.items()
                },
            }
    return None


def life_end(record, index):
    if index < len(record["cards"]):
        return {
            "frame": record["crash_frames"][index],
            "score": record["cards"][index],
            "crashed": True,
        }
    assert index == len(record["cards"]) and record["final"] is not None
    return {"frame": 2400, "score": record["final"], "crashed": False}
