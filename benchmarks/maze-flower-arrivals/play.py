"""Passive observer of the frozen participant's completed flower samples and actual choices."""

from collections import deque
import json
import os
from pathlib import Path
import runpy
import sys

HERE = Path(__file__).resolve().parent


def serve(extra_observer=None):
    project = Path(os.environ["FLOWER_PROJECT"])
    sys.path[:0] = [str(project), os.environ["FLOWER_OFFICIAL"]]
    from kaggle_evaluation.gga import gga_inference_server as server

    original_load = server._load_agent
    log = Path(os.environ["FLOWER_EVENTS"])

    def log_row(row):
        with log.open("a") as file:
            print(json.dumps(row, separators=(",", ":")), file=file)

    def load(*args, **kwargs):
        agent = original_load(*args, **kwargs)
        cls = type(agent.dungeon.room_memory.arrivals)
        remember, route = cls.remember, cls.route

        def read_memory(memory, identity, frame, arrival):
            remember(memory, identity, frame, arrival)
            if arrival and arrival != identity[-1]:
                log_row(
                    dict(
                        kind="sample",
                        frame=frame,
                        visit=memory.visit,
                        ordinary=identity[-1],
                        arrival=arrival,
                    )
                )

        def read_choice(memory, cells, ordinary, reserve):
            key = route(memory, cells, ordinary, reserve)
            if key:
                frame, a, b, _, tile = memory.intercept
                now = memory.landing.now
                log_row(
                    dict(
                        kind="choice",
                        frame=frame,
                        witnesses=[a, b],
                        ordinary=ordinary,
                        key=key,
                        tile=tile,
                        floor=now.floor,
                        charge=now.charge,
                        food=now.food,
                        reserve=reserve,
                    )
                )
            return key

        cls.remember = read_memory
        cls.route = read_choice
        from route_trace import attach

        attach(agent, log_row)
        if extra_observer is not None:
            extra_observer(agent, log, log_row)
        return agent

    server._load_agent = load
    runpy.run_path(str(project / "practice_notebook.py"), run_name="__main__")


def main(server_file=__file__):
    project, official, _, out = map(lambda p: Path(p).resolve(), sys.argv[1:5])
    sys.path[:0] = [str(project), str(official), str(HERE.parent / "maze-next-floor")]
    import practice_notebook as practice
    import record_pair

    log = out / "arrivals.jsonl"
    os.environ.update(
        FLOWER_PROJECT=str(project),
        FLOWER_OFFICIAL=str(official),
        FLOWER_EVENTS=str(log),
    )
    original = practice.Observations.record
    previous = deque(maxlen=6)
    position = 0
    through = -1

    def observe(observer, file, packet, reply, elapsed):
        nonlocal position, through
        original(observer, file, packet, reply, elapsed)
        f = packet["frame"]
        previous.append((f, packet["image"]))
        events = []
        if log.is_file():
            with log.open() as source:
                source.seek(position)
                events = [json.loads(line) for line in source]
                position = source.tell()
        for row in events:
            center = row["frame"]
            for snapshot, jpeg in previous:
                if center - 8 <= snapshot <= center + 8:
                    (out / f"flower-{snapshot}.jpg").write_bytes(jpeg)
            if row["kind"] == "choice":
                through = max(through, center + 36)
        if f <= through:
            (out / f"flower-{f}.jpg").write_bytes(packet["image"])

    practice.Observations.record = observe
    practice.__file__ = server_file
    record_pair.main()


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1].startswith("--serve"):
        serve()
    else:
        main()
