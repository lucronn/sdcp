"""Observe when the participant starts a remembered crossing in ordinary practice."""

import json
import os
import runpy
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
APRIL_PICTURES = {
    808,
    816,
    824,
    832,
    840,
    848,
    856,
    864,
    3016,
    3020,
    3024,
    3032,
    3040,
    3048,
    3056,
    3064,
}


def serve():
    project = Path(os.environ["SDCP_HARVEST_PROJECT"])
    sys.path[:0] = [str(project), os.environ["SDCP_HARVEST_OFFICIAL"]]
    from kaggle_evaluation.gga import gga_inference_server as server

    original = server._load_agent
    log = Path(os.environ["SDCP_HARVEST_LOG"])

    def write(event):
        with log.open("a") as f:
            print(json.dumps(event, separators=(",", ":")), file=f)

    def load(*args, **kwargs):
        agent = original(*args, **kwargs)
        cls = type(agent.dungeon.room_memory.reserves.harvest)
        original_begin = cls.begin

        def begin(history, cells, budget):
            key = original_begin(history, cells, budget)
            if key is not None:
                write(
                    dict(
                        kind="begin",
                        frame=history.current.frame,
                        budget=budget,
                        plan=[
                            dict(
                                frame=p.frame,
                                key=p.key,
                                charge=p.charge,
                                food=p.food,
                                floor=p.floor,
                            )
                            for p in history.replay
                        ],
                    )
                )
            return key

        cls.begin = begin
        step = agent.step

        def watched(obs, tools):
            active = agent.dungeon.room_memory.reserves.harvest.replay
            old = active[0].frame if active else None
            before = len(active)
            reply = step(obs, tools)
            if before:
                after = agent.dungeon.room_memory.reserves.harvest.replay
                write(
                    dict(
                        kind="follow",
                        frame=obs.frame,
                        expected_source=old,
                        remaining_before=before,
                        remaining_after=len(after),
                        tool=reply.tool,
                        params=reply.params,
                    )
                )
            return reply

        agent.step = watched
        return agent

    server._load_agent = load
    runpy.run_path(str(project / "practice_notebook.py"), run_name="__main__")


def main():
    project, official, _, out = (Path(a).resolve() for a in sys.argv[1:5])
    sys.path[:0] = [str(project), str(official), str(HERE.parent / "maze-next-floor")]
    import practice_notebook as practice
    import record_pair

    practice.__file__ = __file__
    os.environ.update(
        SDCP_HARVEST_PROJECT=str(project),
        SDCP_HARVEST_OFFICIAL=str(official),
        SDCP_HARVEST_LOG=str(out / "harvest.jsonl"),
    )
    if sys.argv[6] == "2026-04-17":
        record = practice.Observations.record

        def observe(observer, log, packet, reply, elapsed):
            if packet["frame"] in APRIL_PICTURES:
                (out / f"divergence-{packet['frame']}.jpg").write_bytes(packet["image"])
            return record(observer, log, packet, reply, elapsed)

        practice.Observations.record = observe
    record_pair.main()


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1].startswith("--serve"):
        serve()
    else:
        main()
