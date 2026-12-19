"""Time production timing writers on the same original cross-game observations."""

import gzip
from hashlib import sha256
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from time import perf_counter_ns, thread_time_ns

GAMES = ("off_line", "blarglike", "cavebots", "asteroid_capitalist")
FIELDS = (
    "frame",
    "seconds",
    "ok",
    "agent_wall_ns",
    "agent_thread_cpu_ns",
    "agent_clock",
)


def measure(project, source, repeats):
    sys.path.insert(0, str(project))
    from practice_timing import text_writer
    from practice_clock_file import mapped_events, mapped_writer

    data = json.loads(gzip.decompress(source.read_bytes()))
    events = [{k: r[k] for k in FIELDS} for name in GAMES for r in data[name]]
    sessions = {r["agent_clock"]["session"] for r in events}
    assert len(events) == 596 and len(sessions) == 1
    session = sessions.pop()
    expected = sha256(
        "".join(json.dumps(r) + "\n" for r in events).encode()
    ).hexdigest()
    args = [
        (
            r["frame"],
            r["seconds"],
            r["ok"],
            r["agent_clock"]["start_ns"],
            r["agent_clock"]["end_ns"],
            r["agent_thread_cpu_ns"],
        )
        for r in events
    ]
    pairs = []
    for pair in range(repeats):
        records = []
        for mode in ("text", "mapped") if pair % 2 == 0 else ("mapped", "text"):
            with TemporaryDirectory() as scratch:
                folder = Path(scratch)
                output = folder / "agent-timings.jsonl"
                writer = text_writer if mode == "text" else mapped_writer
                path = output if mode == "text" else folder / "agent-timings.bin"
                full_cpu, full_wall = thread_time_ns(), perf_counter_ns()
                with writer(path, session) as save:
                    start_cpu, start_wall = thread_time_ns(), perf_counter_ns()
                    for args_for_event in args:
                        save(*args_for_event)
                    record_wall = perf_counter_ns() - start_wall
                    record_cpu = thread_time_ns() - start_cpu
                export_cpu = export_wall = 0
                if mode == "mapped":
                    start_cpu, start_wall = thread_time_ns(), perf_counter_ns()
                    with mapped_events(folder, session) as reader:
                        while reader.readline():
                            pass
                    export_wall = perf_counter_ns() - start_wall
                    export_cpu = thread_time_ns() - start_cpu
                total_wall = perf_counter_ns() - full_wall
                total_cpu = thread_time_ns() - full_cpu
                digest = sha256(output.read_bytes()).hexdigest()
                assert digest == expected
                records.append(
                    dict(
                        mode=mode,
                        record_cpu_ns=record_cpu,
                        record_wall_ns=record_wall,
                        export_cpu_ns=export_cpu,
                        export_wall_ns=export_wall,
                        total_cpu_ns=total_cpu,
                        total_wall_ns=total_wall,
                        jsonl_sha256=digest,
                    )
                )
        pairs.append(records)
    return dict(
        corpus_sha256=sha256(source.read_bytes()).hexdigest(),
        events=len(events),
        jsonl_sha256=expected,
        pairs=pairs,
    )


if __name__ == "__main__":
    spec = json.loads(Path(__file__).with_name("protocol.json").read_bytes())
    print(
        json.dumps(
            measure(Path(sys.argv[1]).resolve(), Path(sys.argv[2]), spec["pairs"]),
            indent=2,
        )
    )
