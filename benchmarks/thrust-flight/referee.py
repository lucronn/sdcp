"""Count photographed passages on the original game feed, outside the contestant."""

import json
from hashlib import sha256
from io import BytesIO
from pathlib import Path

import numpy as np
import polars as pl
from PIL import Image
from scoreboard import read_score

HERE = Path(__file__).resolve().parent
PROTOCOL = json.loads((HERE / "protocol.json").read_bytes())


def bands(indices):
    return (
        np.split(indices, np.where(np.diff(indices) > 1)[0] + 1) if len(indices) else ()
    )


GAME_OVER = np.asarray(Image.open(HERE / "game-over.png").convert("1"))


def read_scene(data):
    """Locate the plane's blue body and both cyan columns in half-size organizer photos."""
    with Image.open(BytesIO(data)) as im:
        assert im.size == tuple(PROTOCOL["viewport"])
        im.draft("RGB", (400, 300))
        pixels = np.asarray(im).astype(np.int16)
    r, g, b = pixels.transpose(2, 0, 1)
    # Field photographed beneath the scoreboard. Clouds and stars have low saturation.
    mask = (g > 116) & (b > 145) & (g - r > 85) & (b - g >= 8) & (b - g < 48)
    mask[:31] = False
    obstacles = []
    for xs in bands(np.flatnonzero(mask.sum(axis=0) >= 30)):
        if len(xs) < 3 or len(xs) > 26:
            continue
        occupied = mask[31:, xs].mean(axis=1) >= 0.55
        sky = [ys for ys in bands(np.flatnonzero(~occupied)) if len(ys) > 22]
        if not sky or sky[0][0] < 2:
            continue
        gap = (sky[0][0] + 31, sky[-1][-1] + 31)
        obstacles.append((int(xs[0]), int(xs[-1]), int(gap[0]), int(gap[-1])))
    # The fuselage stays in the left third of the image. Use its brighter blue print
    # independently of the two cyan pillar bands, even as it passes between them.
    body = (b > 160) & (g > 95) & (b - r > 104) & (b - g > 50)
    ys, xs = np.nonzero(body[31:, 128:155])
    plane = None
    if len(xs) >= 19 and xs.max() - xs.min() >= 5 and ys.max() - ys.min() < 24:
        plane = [
            round(float(np.median(xs + 128)), 1),
            round(float(np.median(ys + 31)), 1),
        ]
    # The photographed white words remain on top of the plane on some loss screens.
    letters = np.all(pixels[153:180, 160:240] > 190, axis=2)
    over = (letters & GAME_OVER).sum() >= 0.85 * GAME_OVER.sum() and (
        letters ^ GAME_OVER
    ).sum() < 0.30 * GAME_OVER.sum()
    return plane, obstacles, over


class Crossings:
    def __init__(self):
        self.tracks = []
        self.events = []
        self.first_gate = None
        self.approaches = []
        self.attempt = 0
        self.dead = False

    def observe(self, tick, key, plane, gates, over):
        if over and not self.dead:
            self.dead = True
            self.tracks = []
        if self.dead and plane and not over:
            self.dead = False
            self.attempt += 1
        active = []
        for l, r, top, bottom in gates:
            if (
                self.attempt == 0
                and not self.dead
                and l > 285
                and r - l >= 6
                and (not self.approaches or tick - self.approaches[-1]["frame"] > 55)
            ):
                self.approaches.append(
                    {"frame": tick, "upper": top, "lower": bottom, "picture": key}
                )
            if self.first_gate is None and r - l >= 6:
                self.first_gate = {
                    "frame": tick,
                    "picture": key,
                    "upper": top,
                    "lower": bottom,
                }
            matches = [
                old
                for old in self.tracks
                if old["tick"] == tick - 1
                and abs(old["top"] - top) <= 2
                and abs(old["bottom"] - bottom) <= 2
                and -6 <= l - old["left"] <= 1
                and -6 <= r - old["right"] <= 1
            ]
            item = matches[0] if len(matches) == 1 else {}
            item.update(tick=tick, left=l, right=r, top=top, bottom=bottom)
            if plane is not None and not self.dead:
                x, y = plane
                witness = {
                    "frame": tick,
                    "picture": key,
                    "plane": plane,
                    "gate": [l, r, top, bottom],
                }
                if l >= x + 9:
                    item["before"] = witness
                elif l <= x <= r and top + 2 <= y <= bottom - 2 and "before" in item:
                    item.setdefault("inside", witness)
                elif r < x - 8 and "inside" in item and not item.get("counted"):
                    item["counted"] = True
                    self.events.append(
                        {
                            "attempt": self.attempt + 1,
                            "before": item["before"],
                            "inside": item["inside"],
                            "after": witness,
                        }
                    )
            active.append(item)
        self.tracks = active


def check(root, case, role, notebook, *, folder=None, course=None, score_reader=read_score):
    if folder is None:
        folder = root / (case + "-" + role)
    packets = json.loads((folder / "pictures.json").read_bytes())
    turns = [
        json.loads(line) for line in (folder / "turns.jsonl").read_bytes().splitlines()
    ]
    practice = json.loads((folder / "practice.json").read_bytes())
    (game,) = json.loads((folder / "gga_run_details.json").read_bytes())[
        "per_game_results"
    ]
    (saved,) = pl.read_parquet(folder / "submission.parquet").to_dicts()
    assert (
        saved == practice["gateway_row"] and saved["score"] == game["normalized_score"]
    )
    assert practice["notebook_sha256"] == notebook
    cfg = PROTOCOL["cases"][case] if course is None else course
    assert (
        practice["practice_date"] == cfg["day"]
        and practice["practice_seed_salt"] == cfg["salt"]
    )
    assert all(packets[0]["info"].get(k) == cfg[k] for k in ("description", "controls"))
    assert not {"game_id", "title", "genre"}.intersection(packets[0]["info"])
    cadence = game["cadence_stats"]
    clean = (
        game["status"] == "ok"
        and game["elapsed_s"] == practice["game_s"] == 45
        and len(turns) == len(packets) == game["steps"] == cadence["replies"] == 224
        and not game["action_errors"]
        and not any(
            cadence[k]
            for k in ("refused", "replaced", "dropped", "relaunches", "reloads")
        )
        and not any(practice[k] for k in ("agent_errors", "refused", "dropped"))
        and not game["render_stats"]["input_timeouts"]
        and not game["render_stats"]["wall_capped_s"]
    )
    cross = Crossings()
    endings = []
    prior_score = None
    peak = None
    unreadable = 0
    last_read = None
    for idx, (record, row) in enumerate(zip(packets, turns, strict=True)):
        tick = (idx + 1) * 4
        assert (
            tick == record["frame"] == row["frame"]
            and row["image_sha256"] == record["image"]
        )
        if idx:
            ack = row["previous"]
            clean = (
                clean
                and ack["ok"]
                and ack["tool"] == turns[idx - 1]["tool"]
                and tick - 4 < ack["run_frame"] <= ack["received_frame"] <= tick
            )
        assert len(record["recent"]) == 4 and record["recent"][-1] == [
            tick / 20,
            record["image"],
        ]
        for i, (seconds, key) in enumerate(record["recent"]):
            frame = tick - 3 + i
            assert seconds == frame / 20
            jpeg = (folder / "pictures" / (key + ".jpg")).read_bytes()
            assert sha256(jpeg).hexdigest() == key
            reading = score_reader(jpeg)
            if reading is None:
                unreadable += 1
            else:
                last_read = {"score": reading, "frame": frame, "picture": key}
            if (
                reading is not None
                and prior_score
                and prior_score["score"] == reading
                and (peak is None or reading > peak["score"])
            ):
                peak = {"score": reading, "first": prior_score, "second": last_read}
            prior_score = last_read if reading is not None else None
            plane, gates, over = read_scene(jpeg)
            if over and not cross.dead:
                endings.append({"frame": frame, "picture": key})
            cross.observe(frame, key, plane, gates, over)
    counts = {}
    for e in cross.events:
        counts[e["attempt"]] = counts.get(e["attempt"], 0) + 1
    return {
        "clean": bool(clean),
        "game_s": game["elapsed_s"],
        "seed": game["seed"],
        "replies": len(turns),
        "drawn": game["picture_stats"]["drawn"],
        "camera_frames": 4 * len(turns),
        "raw_score": game["score"],
        "saved_score": saved["score"],
        "first_gate": cross.first_gate,
        "approaches": cross.approaches,
        "gates": max(counts.values(), default=0),
        "attempts_with_crossings": counts,
        "passages": cross.events,
        "endings": endings,
        "final_picture": packets[-1]["image"],
        "peak_score": peak,
        "last_readable_score": last_read,
        "unreadable_scores": unreadable,
    }
