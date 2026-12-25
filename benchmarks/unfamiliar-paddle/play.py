"""Play a saved notebook and archive the original JPEG observations delivered by the gateway."""

import argparse
from collections import deque
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
import errno
from hashlib import sha256
import json
import os
from pathlib import Path
import stat
import sys


class PictureRecorder:
    """Write original JPEGs off the request thread, with at most two queued batches."""

    def __init__(self, output, *, reference=None):
        self.directory = output / "pictures"
        self.directory.mkdir()
        self.seen = set()
        self.history = []
        self.writer = ThreadPoolExecutor(max_workers=1)
        self.batches = deque()
        self.error = None
        self.reference = reference
        self.shared_files = self.shared_bytes = 0
        self.full_requests = None
        self.last_catalog = None
        self.request_index = None

    def _link_matching(self, destination, jpeg):
        pending = destination.with_suffix(".link")
        try:
            os.link(self.reference / destination.name, pending, follow_symlinks=False)
        except (NotImplementedError, FileNotFoundError, NotADirectoryError, PermissionError):
            return False
        except OSError as exc:
            if exc.errno in {errno.EXDEV, errno.ENOTSUP, errno.EOPNOTSUPP, errno.EMLINK, errno.ENOSYS}:
                return False
            raise
        try:
            info = pending.lstat()
            if not stat.S_ISREG(info.st_mode) or info.st_size != len(jpeg):
                return False
            try:
                matches = pending.read_bytes() == jpeg
            except OSError:
                return False
            if matches:
                pending.replace(destination)
            return matches
        finally:
            pending.unlink(missing_ok=True)

    def _write(self, batch, request_line):
        for key, jpeg in batch:
            destination = self.directory / (key + ".jpg")
            if self.reference is not None and self._link_matching(destination, jpeg):
                self.shared_files += 1
                self.shared_bytes += len(jpeg)
            else:
                destination.write_bytes(jpeg)
        if request_line is not None:
            self.request_index.write(request_line)

    def _wait_oldest(self):
        try:
            self.batches.popleft().result()
        except BaseException as exc:
            self.error = exc
            raise

    def observe(self, packet, tools=None, request=None):
        if self.error is not None:
            raise self.error
        try:
            self._observe(packet, tools, request)
        except BaseException as exc:
            self.error = exc
            raise

    def _observe(self, packet, tools, request):
        full = request is not None
        if (tools is not None) != full or (self.full_requests is not None and full != self.full_requests):
            raise ValueError("A complete camera needs the organizer request and catalog on every turn")
        self.full_requests = full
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
        line = None
        if full:
            if self.request_index is None:
                self.request_index = (self.directory.parent / "camera-requests.jsonl.tmp").open("xb")
            # The camera already owns the current JPEG and recent strip. Only
            # older history can introduce another image to its existing store.
            extra = {k: v for k, v in packet.items() if k not in
                     ("frame", "elapsed_s", "image", "frames", "held", "history")}
            older = [[t, remember(jpg)] for t, jpg in packet["history"]]
            wire = request.SerializeToString(deterministic=True)
            context = dict(frame=packet["frame"], fields=extra, history=older,
                           wire_bytes=len(wire), wire_sha256=sha256(wire).hexdigest())
            catalog = json.dumps(tools, separators=(",", ":"), allow_nan=False)
            if catalog != self.last_catalog:
                context["tools"] = tools
                self.last_catalog = catalog
            # Freeze the current fields before the organizer mutates its next turn.
            line = (json.dumps(context, separators=(",", ":"), allow_nan=False) + "\n").encode()
        if new or line is not None:
            self.batches.append(self.writer.submit(self._write, new, line))
        self.history.append(dict(frame=packet["frame"], seconds=packet["elapsed_s"],
                                 image=key, recent=recent, held=deepcopy(packet["held"]),
                                 info=deepcopy(packet["info"]) if not self.history else None))

    def finish(self):
        try:
            if self.error is not None:
                raise self.error
            while self.batches:
                self._wait_oldest()
        finally:
            self.writer.shutdown(wait=True)
            if self.request_index is not None:
                self.request_index.close()
        output = self.directory.parent
        pending = output / "pictures.json.tmp"
        pending.write_text(json.dumps(self.history, separators=(",", ":")) + "\n")
        if self.request_index is not None:
            (output / "camera-requests.jsonl.tmp").replace(output / "camera-requests.jsonl")
        pending.replace(output / "pictures.json")
        if self.reference is not None:
            stats = dict(unique_files=len(self.seen), shared_files=self.shared_files, shared_bytes=self.shared_bytes)
            (output / "camera-storage.json").write_text(json.dumps(stats, indent=2) + "\n")


def play(project, kit, notebook, output, game, minutes, day, seed_salt=None, *, published=False, cave_digs=False, profile_decisions=False, reference=None, camera_filter=None):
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
        if camera_filter is not None:
            packet = camera_filter(packet)
        info = packet["info"]
        if not published:
            assert not {"title", "game_id", "genre"}.intersection(info)
        if recorder is None:
            recorder = PictureRecorder(output, reference=reference)
        request = original(gateway, packet, tools)
        recorder.observe(packet, tools, request)
        return request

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
                empty = PictureRecorder(output, reference=reference)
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
    p.add_argument("--reuse-camera", type=lambda path: Path(path).resolve(), metavar="PICTURES",
                   help="Share exact JPEG files from an earlier recording's immutable pictures directory")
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
        reference=args.reuse_camera,
    )
