"""Play a saved notebook and archive the original JPEG observations delivered by the gateway."""

import argparse
from collections import deque
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
import os
from pathlib import Path
import sys


class PictureRecorder:
    """Write original JPEGs off the request thread, with at most two queued batches."""

    def __init__(self, output):
        self.directory = output / "pictures"
        self.directory.mkdir()
        self.seen = set()
        self.history = []
        self.writer = ThreadPoolExecutor(max_workers=1)
        self.batches = deque()
        self.error = None

    def _write(self, batch):
        for key, jpeg in batch:
            (self.directory / (key + ".jpg")).write_bytes(jpeg)

    def _wait_oldest(self):
        try:
            self.batches.popleft().result()
        except BaseException as exc:
            self.error = exc
            raise

    def observe(self, packet):
        if self.error is not None:
            raise self.error
        if len(self.batches) == 2:
            self._wait_oldest()
        new = []

        def remember(jpeg):
            jpeg = bytes(jpeg)
            key = sha256(jpeg).hexdigest()
            if key not in self.seen:
                self.seen.add(key)
                new.append((key, jpeg))
            return key

        recent = [[elapsed, remember(jpg)] for elapsed, jpg in packet["frames"]]
        key = remember(packet["image"])
        if new:
            self.batches.append(self.writer.submit(self._write, new))
        self.history.append(dict(frame=packet["frame"], seconds=packet["elapsed_s"],
                                 image=key, recent=recent, held=packet["held"],
                                 info=packet["info"] if not self.history else None))

    def finish(self):
        try:
            if self.error is not None:
                raise self.error
            while self.batches:
                self._wait_oldest()
        finally:
            self.writer.shutdown(wait=True)
        output = self.directory.parent
        pending = output / "pictures.json.tmp"
        pending.write_text(json.dumps(self.history, separators=(",", ":")) + "\n")
        pending.replace(output / "pictures.json")


def play(project, kit, notebook, output, game, minutes, day, seed_salt=None, *, published=False, cave_digs=False, profile_decisions=False):
    from datetime import date
    from types import SimpleNamespace

    sys.path[:0] = [str(project), str(kit)]
    os.environ.update(
        GGA_ROOT=str(kit), GGA_HEADLESS="1", GGA_GAMES=game, GGA_MINUTES=str(minutes)
    )
    import practice_notebook as practice
    from kaggle_evaluation import gga_gateway

    original = gga_gateway.GGAGateway._observation_request
    recorder = None
    new_output = not output.exists()

    def observed(gateway, packet, tools):
        nonlocal recorder
        info = packet["info"]
        if not published:
            assert not {"title", "game_id", "genre"}.intersection(info)
        if recorder is None:
            recorder = PictureRecorder(output)
        recorder.observe(packet)
        return original(gateway, packet, tools)

    gga_gateway.GGAGateway._observation_request = observed
    try:
        args = SimpleNamespace(
            games=game,
            minutes=minutes,
            notebook=notebook,
            output=output,
            practice_date=date.fromisoformat(day),
            practice_seed_salt=seed_salt,
            hash_frames=True,
            cave_digs=(published or cave_digs) and game == "cavebots",
            maze_motion=False,
            reuse_tool_catalog=True,
            profile_decisions=profile_decisions,
        )
        practice.practice(args, kit)
    except FileExistsError as exc:
        if exc.filename and Path(exc.filename) == output:
            new_output = False
        raise
    finally:
        gga_gateway.GGAGateway._observation_request = original
        if recorder is not None:
            recorder.finish()
        elif new_output and output.is_dir():
            # A practice failure before the first picture has an empty camera.
            # Only the process that created pictures/ may publish its manifest.
            try:
                empty = PictureRecorder(output)
            except FileExistsError:
                pass
            else:
                empty.finish()


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("project", "kit", "notebook", "output"):
        p.add_argument(name, type=lambda s: Path(s).resolve())
    p.add_argument("game")
    p.add_argument("--minutes", type=float, default=0.5)
    p.add_argument("--day", default="2026-12-19")
    p.add_argument("--seed-salt")
    p.add_argument("--published", action="store_true", help="Record an organizer-published game with its normal info fields")
    p.add_argument("--cave-digs", action="store_true", help="Record pictured excavation evidence in an anonymous Cavebots run")
    p.add_argument("--profile-decisions", action="store_true", help="Measure request preparation, participant time and reply delivery")
    args = p.parse_args()
    play(
        args.project,
        args.kit,
        args.notebook,
        args.output,
        args.game,
        args.minutes,
        args.day,
        args.seed_salt,
        published=args.published,
        cave_digs=args.cave_digs,
        profile_decisions=args.profile_decisions,
    )
