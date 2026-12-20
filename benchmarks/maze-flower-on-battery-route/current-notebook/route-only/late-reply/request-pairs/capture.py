"""Instrument the installed maze practice builder and retain complete requests after play."""

import argparse
from contextlib import ExitStack
import gc
import gzip
from hashlib import sha256
from io import BytesIO
import json
import os
from pathlib import Path
import resource
import sys
import tarfile
import threading
import time
from unittest.mock import patch


BOOK = "565a56a056717c2248f2076502ad709ef9d1e096b8e78cea03681c6ac06bf107"
DAY = "2026-07-23"
TARGETS = {6684, 6688}
COUNTERS = ("ru_minflt", "ru_majflt", "ru_nvcsw", "ru_nivcsw")


def stamp():
    return time.perf_counter_ns(), time.thread_time_ns(), time.process_time_ns()


def usage():
    sample = resource.getrusage(resource.RUSAGE_SELF)
    return [getattr(sample, field) for field in COUNTERS]


def wire(message):
    return message.SerializeToString(deterministic=True)


def read(path):
    return json.loads(path.read_bytes())


def trace(builder, stack):
    build, picture, strip = builder.RequestBuilder.build, builder.picture_request, builder.write_strip
    records, samples, collections = [], {}, []
    owner = threading.get_ident()
    current = previous = gc_start = None
    peak_ns = -1

    def collect(phase, info):
        nonlocal gc_start
        if threading.get_ident() != owner:
            return
        if phase == "start":
            gc_start = stamp()
        elif gc_start is not None:
            collections.append([info["generation"], gc_start, stamp()])
            gc_start = None

    def timed_build(self, observation, tools):
        nonlocal current, previous, peak_ns
        assert current is None and threading.get_ident() == owner
        frame = observation["frame"]
        row = {"frame": frame, "usage_before": usage(), "strips": []}
        current = row, observation
        row["start"] = stamp()
        try:
            message = build(self, observation, tools)
        finally:
            row["end"] = stamp()
            current = None
        row["usage_after"] = usage()
        records.append(row)
        entry = frame, observation, tools, message
        elapsed = row["end"][0] - row["start"][0]
        if elapsed > peak_ns:
            peak_ns = elapsed
            samples["slowest"] = entry
            if previous is not None:
                samples["preceding"] = previous
        if frame in TARGETS:
            samples[str(frame)] = entry
        previous = entry
        return message

    def timed_picture(observation, catalog):
        row, obs = current
        assert obs is observation
        row["picture_start"] = stamp()
        try:
            return picture(observation, catalog)
        finally:
            row["picture_end"] = stamp()

    def timed_strip(target, value):
        row, observation = current
        # Use insertion order, including when frames and history share one list.
        keys = [k for k in observation if k in ("frames", "history")]
        name = keys[len(row["strips"])]
        assert value is observation[name]
        start = stamp()
        try:
            return strip(target, value)
        finally:
            row["strips"].append([name, start, stamp()])

    stack.enter_context(patch.object(builder.RequestBuilder, "build", timed_build))
    stack.enter_context(patch.object(builder, "picture_request", timed_picture))
    stack.enter_context(patch.object(builder, "write_strip", timed_strip))
    gc.callbacks.append(collect)
    stack.callback(gc.callbacks.remove, collect)
    return records, samples, collections


def main(project, official, notebook, work, host):
    import platform

    minutes = {"mac": 6, "linux": 1}[host]
    assert platform.system() == {"mac": "Darwin", "linux": "Linux"}[host]
    assert sha256(notebook.read_bytes()).hexdigest() == BOOK
    os.environ.update(GGA_ROOT=str(official), GGA_GAMES="blarglike", GGA_MINUTES=str(minutes),
                      GGA_HEADLESS="1", LP_NUM_THREADS="1", POLARS_MAX_THREADS="1")
    sys.path[:0] = [str(project), str(official)]
    import practice_notebook as practice
    import practice_tool_catalog as builder

    game = work / "game"
    assert not game.exists()
    args = argparse.Namespace(notebook=notebook, official=official, output=game, games="blarglike",
            minutes=minutes, practice_date=practice.practice_day(DAY), profile_decisions=True,
            reuse_tool_catalog=True, hash_frames=True, maze_motion=True)
    start = time.monotonic_ns()
    with practice.official_dataset(official) as data, ExitStack() as stack:
        records, samples, collections = trace(builder, stack)
        try:
            practice.practice(args, data)
        finally:
            (work / "builder.json.gz").write_bytes(gzip.compress(json.dumps(
                dict(host=host, resource_fields=COUNTERS, rows=records, gc=collections),
                separators=(",", ":")).encode(), mtime=0))
    end = time.monotonic_ns()
    episode = read(game / "practice.json")
    turns = {r["frame"]: r for r in map(json.loads, (game / "turns.jsonl").read_bytes().splitlines())}
    assert episode["steps"] == len(records) == len(turns)
    assert [r["frame"] for r in records] == list(turns)
    assert episode["notebook_sha256"] == BOOK and episode["practice_date"] == DAY
    assert episode["practice_request_builder"] == "reuse-tool-catalog"
    labels = {label: value[0] for label, value in samples.items()}
    assert labels.get("preceding") == (list(turns)[list(turns).index(labels["slowest"])-1]
        if labels["slowest"] != next(iter(turns)) else None)
    proof = {}
    with tarfile.open(work / "requests.tar.gz", "w:gz") as dest:
        for frame, obs, tools, msg in sorted({v[0]: v for v in samples.values()}.values()):
            raw = wire(msg)
            assert raw == wire(builder.stock(obs, tools)) == wire(builder.RequestBuilder().build(obs, tools))
            image = sha256(obs["image"]).hexdigest()
            assert image == turns[frame]["image_sha256"] and len(obs["image"]) == turns[frame]["image_bytes"]
            info = tarfile.TarInfo(f"{frame}.pb")
            info.size = len(raw)
            dest.addfile(info, BytesIO(raw))
            proof[frame] = dict(sha256=sha256(raw).hexdigest(), bytes=len(raw),
                fields={k: len(wire(v)) for k,v in msg.args[0].dict_value.payload_map[
                    "observation"].dict_value.payload_map.items()}, image=image,
                picture_bytes=len(obs["image"]), strip_bytes={k: sum(len(v) for _,v in obs[k])
                    for k in ("frames","history")})
    job = dict(host=host, minutes=minutes, start_ns=start, end_ns=end, notebook=BOOK, date=DAY,
               labels=labels, samples=proof, builder=sha256(Path(builder.__file__).read_bytes()).hexdigest())
    (work / "capture.json").write_text(json.dumps(job, indent=2)+"\n")
    print(host, episode["steps"], labels, flush=True)


if __name__ == "__main__":
    project, official, notebook, work = (Path(v).resolve() for v in sys.argv[1:5])
    main(project, official, notebook, work, sys.argv[5])
