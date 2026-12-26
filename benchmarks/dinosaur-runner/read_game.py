"""Read confirmed obstacle passes and the distance counter from archived organizer pictures."""

import json
import tarfile
from collections import Counter
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from zlib import crc32

import numpy as np
import polars as pl
from PIL import Image
from seeded_series import LANDING_SALT, SHORT_SALT

HERE = Path(__file__).resolve().parent
CASES = {
    "installed": ("installed", "2026-12-21", 30),
    "control": ("start-only", "2026-12-21", 30),
    "endurance": ("installed", "2026-12-22", 120),
    "repair": ("candidate", "2026-12-22", 120),
    "reserve-installed": ("installed", "2026-12-23", 60),
    "reserve-candidate": ("candidate", "2026-12-23", 60),
    "original-candidate": ("candidate", "2026-12-21", 30),
    "fresh-installed": ("installed", "2026-12-23", 60),
    "fresh-candidate": ("candidate", "2026-12-23", 60),
}
LANDING_CASES = {
    "landing": ("landing", "2026-12-22", 120),
    "landing-reserve-installed": ("installed", "2026-12-24", 60),
    "landing-reserve": ("landing", "2026-12-24", 60),
    "landing-original": ("landing", "2026-12-21", 30),
}
SLOTS = (711, 726, 740, 755, 770)
# Last digits are human-labelled from original Mac pictures. Two positions
# provide independent examples for the glyphs most affected by raster scaling.
DIGITS = [
    (0, 44, 0),
    (1, 44, 3),
    (2, 44, 4),
    (4, 48, 4),
    (5, 52, 4),
    (7, 56, 4),
    (9, 60, 4),
    (3, 68, 4),
    (6, 76, 4),
    (8, 80, 4),
    (4, 108, 3),
    (1, 240, 2),
]


class Game:
    def __init__(self, path):
        with tarfile.open(path) as tape:
            self.files = {
                member.name: tape.extractfile(member).read() for member in tape
            }
        self.practice = self.json("practice.json")
        (self.gateway,) = self.json("gga_run_details.json")["per_game_results"]
        self.stream = self.json("pictures.json")
        self.turns = [
            json.loads(line) for line in self.files["turns.jsonl"].splitlines()
        ]
        self.images = {}
        self.controls = {}
        for observation, turn in zip(self.stream, self.turns, strict=True):
            assert (
                observation["frame"] == turn["frame"]
                and observation["seconds"] == turn["seconds"]
            )
            assert observation["image"] == turn["image_sha256"]
            assert observation["recent"][-1] == [turn["seconds"], observation["image"]]
            for seconds, key in observation["recent"]:
                n = round(seconds * 20)
                assert n / 20 == seconds
                assert self.images.setdefault(n, key) == key
            self.controls[turn["frame"]] = [turn["tool"], turn["params"]]
        for name, data in self.files.items():
            if name.startswith("pictures/"):
                assert name == "pictures/" + sha256(data).hexdigest() + ".jpg"

    def json(self, name):
        return json.loads(self.files[name])

    def picture(self, frame):
        return Image.open(
            BytesIO(self.files["pictures/" + self.images[frame] + ".jpg"])
        )

    def verify(self, study):
        rules = json.loads((HERE / "protocol.json").read_bytes())
        role, date, duration = (CASES | LANDING_CASES)[study]
        ids = (
            rules
            if role == "installed"
            else json.loads((HERE / (role + ".json")).read_bytes())
        )
        served = self.json("served.json")
        assert (
            self.practice["notebook_sha256"]
            == self.json("notebook/listening.json")["notebook_sha256"]
            == served["notebook"]
            == ids["notebook"]
        )
        assert self.practice["source_sha256"] == served["agent"] == ids["agent"]
        game = self.gateway
        scores = pl.read_parquet(BytesIO(self.files["submission.parquet"])).to_dicts()
        assert (
            scores == [self.practice["gateway_row"]]
            and scores[0]["game_id"]
            == game["game_id"]
            == self.practice["game"]
            == "field-a"
        )
        assert game["seed"] == self.practice["seed"] and game["status"] == "ok"
        salt = None
        if study.startswith("fresh-"):
            salt = SHORT_SALT
        elif study.startswith("landing-reserve"):
            salt = LANDING_SALT
        assert self.practice.get("practice_seed_salt") == salt
        expected_seed = crc32((salt + ":field-a").encode()) if salt else 3510301554
        assert game["seed"] == expected_seed
        assert game["score"] == self.practice["raw_score"]
        assert self.practice["practice_date"] == date
        assert (
            self.practice["wall_capped_s"] is None
            and game["picture_stats"]["drawn"] == duration * 20
        )
        metadata = self.stream[0]["info"]
        assert not {"title", "game_id", "genre"}.intersection(metadata)
        assert (
            metadata["width"],
            metadata["height"],
            metadata["fps"],
            metadata["grid_frames"],
        ) == (800, 600, 20, 4)
        for key in ("description", "controls"):
            assert metadata[key] == rules[key]
        assert all(r["info"] is None for r in self.stream[1:])
        assert (
            len(self.controls)
            == len(self.stream)
            == self.practice["steps"]
            == game["steps"]
            == game["cadence_stats"]["replies"]
        )
        refer = {key for key in self.images.values()}
        assert refer == {Path(f).stem for f in self.files if f.startswith("pictures/")}
        assert all(self.controls[r["frame"]][0] == r["tool"] for r in self.turns)
        frames = [r["frame"] for r in self.turns]
        assert frames == sorted(set(frames)) and set(frames) <= set(
            range(4, duration * 20, 4)
        )
        for prev, row in zip(self.turns, self.turns[1:]):
            receipt = row["previous"]
            assert (
                receipt["tool"] == prev["tool"]
                and receipt["ok"]
                and not receipt.get("error")
            )
        log = self.files["notebook/server.log"].decode().splitlines()
        assert (
            sum(s.startswith("[GGA InferenceServer] Loaded agent:") for s in log) == 1
        )
        assert "[GGA InferenceServer] Agent error:" not in log
        return dict(
            scheduled=duration * 5 - 1,
            replies=len(frames),
            frames=len(self.images),
            missing_turns=sorted(set(range(4, duration * 20, 4)) - set(frames)),
            missing_pictures=sorted(
                set(range(1, duration * 20 - 3)) - self.images.keys()
            ),
            seed=game["seed"],
            official_score=game["score"],
            dropped=game["cadence_stats"]["dropped"],
            refused=game["cadence_stats"]["refused"],
            replaced=game["cadence_stats"]["replaced"],
            callback_errors=game["action_errors"],
            commands=dict(Counter(t["tool"] for t in self.turns)),
        )


def glyph(image, slot):
    x = SLOTS[slot]
    mask = image.crop((x, 97, x + 15, 113)).point(
        [255 if v < 150 else 0 for v in range(256)]
    )
    b = mask.getbbox()
    if b is None or b[2] - b[0] < 3 or b[3] - b[1] < 8:
        return None
    return np.array(mask.crop(b).resize((12, 14), Image.Resampling.NEAREST)) > 0


def templates():
    source = Game(HERE / "mac-installed.tar.xz")
    return [
        (digit, glyph(source.picture(frame).convert("L"), slot))
        for digit, frame, slot in DIGITS
    ]


def score(image, fonts):
    digits = []
    for slot in range(5):
        actual = glyph(image, slot)
        if actual is None:
            return None
        distances = {}
        for label, form in fonts:
            difference = int(np.count_nonzero(actual != form))
            distances[label] = min(difference, distances.get(label, 1000))
        choices = sorted((error, label) for label, error in distances.items())
        if choices[0][0] > 18 or choices[1][0] - choices[0][0] < 4:
            return None
        digits.append(str(choices[0][1]))
    return int("".join(digits))


def marks(image):
    black = np.asarray(image) < 155
    # These strips were located on the original 800 x 600 court. The runner
    # is fixed near the left edge. Cacti cross both strips while travelling left.
    floored = int(black[259].sum()) > 350

    def upright(x1, x2):
        return bool((black[231:251, x1:x2].sum(axis=0) >= 8).any())

    ys = np.flatnonzero(black[85:257, 40:82].sum(axis=1) >= 8)
    top = int(ys.min() + 85) if floored and len(ys) else None
    return dict(
        floor=floored,
        approach=floored and upright(122, 154),
        behind=floored and upright(0, 33),
        top=top,
    )


def bursts(frames, gap=4):
    groups = []
    for frame in frames:
        if not groups or frame - groups[-1][-1] > gap:
            groups.append([])
        groups[-1].append(frame)
    return groups


def game_over_reader():
    reference = Game(HERE / "mac-control.tar.xz").picture(596).convert("L")
    boxes = ((269, 137, 531, 157), (375, 183, 426, 230))
    targets = [np.asarray(reference.crop(box)) < 145 for box in boxes]
    assert all(mask.sum() > 300 for mask in targets)

    def matches(image):
        for box, mask in zip(boxes, targets, strict=True):
            observed = np.asarray(image.crop(box)) < 145
            same = np.count_nonzero(observed & mask)
            if same < 0.94 * mask.sum() or same < 0.90 * observed.sum():
                return False
        return True

    return matches


def outcome(game, study, fonts, terminal):
    run = game.verify(study)
    return pictured_outcome(game, run, fonts, terminal)


def pictured_outcome(game, run, fonts, terminal):
    """Count pictured clearances and first impact after validating the organizer recording."""
    snapshots = {}
    cached = {}
    for n, key in sorted(game.images.items()):
        if key not in cached:
            im = game.picture(n).convert("L")
            assert im.size == (800, 600)
            cached[key] = {"score": score(im, fonts), **marks(im), "over": terminal(im)}
        snapshots[n] = cached[key]
    still = [n for n, r in snapshots.items() if r["over"]]
    stop = min(still) if still else max(snapshots)
    front = bursts(n for n, r in snapshots.items() if n <= stop and r["approach"])
    behind = bursts(n for n, r in snapshots.items() if n <= stop and r["behind"])
    passes = []
    used = set()
    for group in behind:
        n = group[0]
        candidates = [f for f in front if 2 <= n - f[0] <= 12 and f[0] not in used]
        if not candidates:
            continue
        approach = candidates[-1][0]
        flight = [
            t
            for t in range(approach, n + 1)
            if t in snapshots and snapshots[t]["top"] is not None
        ]
        if not flight or any(t not in snapshots for t in range(approach, n + 1)):
            continue
        apex = min(flight, key=lambda t: snapshots[t]["top"])
        if snapshots[apex]["top"] >= 185:
            continue
        used.add(approach)
        passes.append(
            dict(approach=approach, airborne=apex, behind=n, picture=game.images[n])
        )
    reads = [
        (n, r["score"])
        for n, r in snapshots.items()
        if r["score"] is not None and n <= stop
    ]
    assert reads
    assert all(a[1] <= b[1] for a, b in zip(reads, reads[1:])), (
        "HUD distance decreased during one life"
    )
    run.update(
        first_frame=min(game.images),
        last_frame=max(game.images),
        first_game_over=still[0] if still else None,
        moving_at_limit=not still
        and len(
            {
                r["score"]
                for n, r in snapshots.items()
                if n >= max(snapshots) - 40 and r["score"] is not None
            }
        )
        >= 3,
        last_reading=list(reads[-1]),
        peak_readable_distance=max(v for _, v in reads),
        score_readings=len(reads),
        clearances=passes,
    )
    return run, snapshots
