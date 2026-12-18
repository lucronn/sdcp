"""Record successful rejoin decisions and the original pictures before and after them."""

import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "maze-long-crossings"))
import observe as harvest_observer


def serve():
    project = Path(os.environ["SDCP_HARVEST_PROJECT"])
    sys.path[:0] = [str(project), os.environ["SDCP_HARVEST_OFFICIAL"]]
    from kaggle_evaluation.gga import gga_inference_server as server

    original = server._load_agent
    target = Path(os.environ["SDCP_FINISH_EVENTS"])

    def load(*args, **kwargs):
        agent = original(*args, **kwargs)
        cls = type(agent.dungeon.room_memory.reserves.harvest)
        normal = cls.rejoin

        def watched(history, cells, player, stairs, charge, proposed):
            paused = history.finish
            key = normal(history, cells, player, stairs, charge, proposed)
            if key is not None:
                plan = history.replay
                with target.open("a") as f:
                    print(
                        json.dumps(
                            dict(
                                frame=history.current.frame,
                                paused_source=paused[0].frame,
                                source=plan[0].frame,
                                source_end=plan[-1].frame,
                                floor=history.current.floor,
                                charge=charge,
                                food=history.current.food,
                                proposed=proposed,
                                key=key,
                                promised=plan[-1].charge,
                                controls=[step.key for step in plan],
                            )
                        ),
                        file=f,
                    )
            return key

        cls.rejoin = watched
        return agent

    server._load_agent = load
    harvest_observer.history_record.serve()


def main():
    project, kit, _, out = (Path(v).resolve() for v in sys.argv[1:5])
    sys.path[:0] = [str(project), str(kit)]
    import practice_notebook as practice

    log = out / "finish.jsonl"
    os.environ["SDCP_FINISH_EVENTS"] = str(log)
    original = practice.Observations.record
    offset = 0
    end = 0

    def record(observer, output, packet, reply, elapsed):
        nonlocal offset, end
        original(observer, output, packet, reply, elapsed)
        frame = packet["frame"]
        if log.is_file():
            with log.open() as f:
                f.seek(offset)
                for line in f:
                    e = json.loads(line)
                    end = max(end, e["frame"] + e["source_end"] - e["source"] + 8)
                offset = f.tell()
        motivating = sys.argv[6] == "2026-04-17" and (
            1368 <= frame <= 1396 or 3648 <= frame <= 3684
        )
        if motivating or frame <= end:
            (out / f"divergence-{frame}.jpg").write_bytes(packet["image"])

    practice.Observations.record = record
    harvest_observer.__file__ = __file__
    harvest_observer.main()


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1].startswith("--serve"):
        serve()
    else:
        main()
