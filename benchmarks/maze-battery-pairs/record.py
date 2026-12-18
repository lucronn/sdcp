"""Observe ordinary game decisions and preserve original frames for battery choices and room exits."""

import json
import os
import runpy
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent


def serve():
    project = Path(os.environ["PAIR_PROJECT"])
    sys.path[:0] = [str(project), os.environ["PAIR_OFFICIAL"]]
    from kaggle_evaluation.gga import gga_inference_server as server

    load_agent = server._load_agent
    log = Path(os.environ["PAIR_EVENTS"])

    def load(*args, **kwargs):
        agent = load_agent(*args, **kwargs)
        cls = type(agent.dungeon.room_memory.pairs)
        normal = cls.route

        def watched(memory, cells, player, stairs, charge, proposed):
            before = memory.targets
            result = normal(memory, cells, player, stairs, charge, proposed)
            if memory.offer or before:
                event = dict(
                    frame=memory.current.frame,
                    floor=memory.current.floor,
                    player=player,
                    charge=charge,
                    food=memory.current.food,
                    proposed=proposed,
                    result=result,
                    before=before,
                    targets=memory.targets,
                    witness=memory.history.get(memory.offer) if memory.offer else None,
                )
                with log.open("a") as f:
                    print(json.dumps(event, separators=(",", ":")), file=f)
            return result

        cls.route = watched
        return agent

    server._load_agent = load
    runpy.run_path(str(project / "practice_notebook.py"), run_name="__main__")


def main():
    project, official, _, out = (Path(a).resolve() for a in sys.argv[1:5])
    sys.path[:0] = [str(project), str(official), str(HERE.parent / "maze-next-floor")]
    import practice_notebook as practice
    import record_pair

    log = out / "pairs.jsonl"
    os.environ.update(
        PAIR_PROJECT=str(project), PAIR_OFFICIAL=str(official), PAIR_EVENTS=str(log)
    )
    practice.__file__ = __file__
    record = practice.Observations.record
    position, through = 0, 0
    floors = set()
    previous = None

    def observe(observer, output, packet, reply, elapsed):
        nonlocal position, through, previous
        record(observer, output, packet, reply, elapsed)
        frame = packet["frame"]
        events = []
        if log.exists():
            with log.open() as f:
                f.seek(position)
                events = [json.loads(line) for line in f]
                position = f.tell()
        if events:
            through = max(through, max(e["frame"] for e in events) + 8)
            floors.update(e["floor"] for e in events)
        h = (
            observer.last_hud[1]
            if observer.last_hud and observer.last_hud[1]["frame"] == frame
            else None
        )
        save = bool(events) or frame <= through
        if h and previous and previous["floor"] in floors:
            if h["floor"] != previous["floor"] or h["battery"] == 0:
                save = True
                floors.discard(previous["floor"])
            elif h["battery"] > previous["battery"]:
                save = True
        if h:
            previous = h
        if save:
            (out / f"divergence-{frame}.jpg").write_bytes(packet["image"])

    practice.Observations.record = observe
    record_pair.main()


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1].startswith("--serve"):
        serve()
    else:
        main()
