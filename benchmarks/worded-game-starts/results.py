"""Score the fixed 1024 × 768 game pictures separately from the contestant."""
import argparse
from functools import lru_cache
from hashlib import file_digest, sha256
from io import BytesIO
import json
from pathlib import Path
import tarfile

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent


def read(path):
    return json.loads(path.read_bytes())


class Episode:
    def __init__(self, folder, notebook, *, seconds=30):
        receipt = read(folder / "gateway.json")
        filename = receipt.get("archive_file", "game.tar.gz")
        if filename not in {"game.tar.gz", "game.tar.xz"}:
            raise ValueError(f"Unexpected game archive name: {filename}")
        path = folder / filename
        with path.open("rb") as f:
            assert file_digest(f, "sha256").hexdigest() == receipt["archive_sha256"]
        with tarfile.open(path) as archive:
            self.rows = [json.loads(line) for line in archive.extractfile("turns.jsonl")]
            self.packets = json.load(archive.extractfile("pictures.json"))
            self.practice = json.load(archive.extractfile("practice.json"))
            official, = json.load(archive.extractfile("gga_run_details.json"))["per_game_results"]
            self.images = {m.name[9:-4]: archive.extractfile(m).read() for m in archive
                           if m.name.startswith("pictures/") and m.isfile()}
        assert self.practice["notebook_sha256"] == receipt["notebook"] == notebook
        assert official["steps"] == official["cadence_stats"]["replies"] == len(self.rows) == self.practice["steps"]
        assert not any(self.practice[k] for k in ("wall_capped_s", "agent_errors", "dropped", "refused"))
        assert not official["action_errors"] and official["status"] == "ok"
        self.frames = []
        grid = []
        for i, (row, packet) in enumerate(zip(self.rows, self.packets, strict=True), 1):
            assert row["frame"] == packet["frame"] and row["image_sha256"] == packet["image"]
            grid.append(row["frame"])
            assert [round(t*20) for t, _ in packet["recent"]] == list(range(row["frame"]-3, row["frame"]+1))
            assert packet["recent"][-1][1] == packet["image"]
            self.frames.extend(packet["recent"])
            if i > 1:
                ack = row["previous"]
                assert ack["ok"] and ack["tool"] == self.rows[i-2]["tool"] and not ack.get("notice")
        assert self.practice["minutes"] * 60 == seconds
        expected = set(range(4, seconds * 20, 4))
        assert grid == sorted(set(grid)) and set(grid) <= expected
        self.missing = sorted(expected - set(grid))
        assert self.practice["decision_grid"]["unobserved_points"] == len(self.missing)
        self.by_frame = {round(t*20): key for t,key in self.frames}
        assert set(self.images) == {key for _, key in self.frames}
        assert all(sha256(data).hexdigest() == key for key, data in self.images.items())

    def image(self, key):
        with Image.open(BytesIO(self.images[key])) as picture:
            assert picture.size == (1024, 768)
            return picture.convert("RGB")


def tetris(episode):
    # Sample the middle of each square on the ten-by-twenty court. The opening
    # is an empty textured board. Comparing the same pixels also detects gray pieces.
    def centers(key):
        return np.asarray(episode.image(key), dtype=np.int16)[82:682:30, 512:812:30]
    empty = centers(episode.frames[0][1])

    @lru_cache(maxsize=None)
    def occupied(key):
        rows, cols = np.where(np.abs(centers(key)-empty).max(axis=2) >= 80)
        return frozenset(zip(rows.tolist(), cols.tolist()))

    first = moving = locked = None
    first_shape = None
    previous = frozenset()
    for t, key in episode.frames:
        cells = occupied(key)
        if len(cells) == 4:
            if first is None:
                first, first_shape = t, cells
            elif cells != first_shape and moving is None:
                moving = t
        settled = previous & cells
        if (locked is None and len(cells) >= 8 and len(settled) >= 4
                and sum(row >= 15 for row, col in settled) >= 4
                and sum(row <= 3 for row, col in cells - previous) >= 3):
            locked = t
        previous = cells
    return dict(first_piece_s=first, verified_movement_s=moving, first_placement_s=locked)


def breakout(episode):
    # Six brick columns and five rows. Use three interior pixels so a passing
    # ball or an edge cannot stand in for a hole in the wall.
    xs = np.array([338,408,478,548,618,686])
    ys = np.array([173,187,201,215,229])
    first = np.asarray(episode.image(episode.frames[0][1]), dtype=np.int16)
    wall = first[ys[:,None], xs]
    assert (np.ptp(wall,axis=2) >= 60).all()
    x0, y0, x1, y1 = 304, 238, 721, 418
    floor = first[y0:y1,x0:x1]

    @lru_cache(maxsize=None)
    def observe(key):
        a = np.asarray(episode.image(key), dtype=np.int16)
        missing = np.ones((5,6), dtype=bool)
        for dx in (-9,0,9):
            sample = a[ys[:,None],xs+dx]
            missing &= (np.ptp(sample,axis=2) < 40) & (np.abs(wall-sample).max(axis=2) >= 40)
        field = a[y0:y1,x0:x1]
        # The ball has a nearly black circular core. Subtract the empty
        # opening so text, lines and the stationary ball give no reading.
        mask = (field.max(axis=2) < 65) & (np.abs(field-floor).max(axis=2) > 100)
        yy, xx = np.where(mask)
        ball = None
        if 15 <= len(xx) <= 90 and 3 <= np.ptp(xx) <= 11 and 3 <= np.ptp(yy) <= 11:
            ball = (int(round(xx.mean())) + x0, int(round(yy.mean())) + y0)
        return frozenset(zip(*np.where(missing))), ball

    trail, losses = [], []
    moving = hit = None
    for t, key in episode.frames:
        missing, ball = observe(key)
        losses.append(missing)
        if ball is not None and moving is None:
            if trail and t - trail[-1][0] > 0.2:
                trail.clear()
            if not trail or trail[-1][1] != ball:
                trail.append((t,ball))
            if len(trail) >= 3 and np.linalg.norm(np.subtract(trail[-1][1], trail[0][1])) >= 8:
                moving = t
        if hit is None and len(losses) >= 4:
            confirmed = set.intersection(*(set(active) for active in losses[-4:]))
            if 0 < len(confirmed) < 30:
                hit = t
    return dict(verified_movement_s=moving, first_confirmed_brick_loss_s=hit,
                bricks_missing_at_finish=len(losses[-1]))


def measure(game, folder, notebook):
    episode = Episode(folder, notebook)
    fields = (tetris if game == "blocks" else breakout)(episode)
    presses = [r["seconds"] for r in episode.rows if r["tool"] == "press_key" and r["params"].get("key") == "Space"]
    return dict(decisions=len(episode.rows), picture_times=len(episode.frames),
                missing_decision_frames=episode.missing, seed=episode.practice["seed"], start_requests_s=presses, **fields)


def report():
    ids = read(HERE / "identity.json")
    results = {game: {role: measure(game, HERE / (game+"-"+role), ids[role])
                      for role in ("installed","trial")} for game in ("blocks","bricks")}
    for pair in results.values():
        assert pair["installed"]["seed"] == pair["trial"]["seed"]
    return results


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--check", action="store_true")
    args = cli.parse_args()
    results = report()
    if args.check:
        assert results == read(HERE / "results.json")
    print(json.dumps(results, indent=2))
