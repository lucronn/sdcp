"""Keep original game pictures and the final control when the battery fallback changes its proposal."""

from collections import deque
import json
import os
from pathlib import Path
import runpy
import sys

HERE = Path(__file__).resolve().parent


def serve():
    project = Path(os.environ["FLOWER_PROJECT"])
    sys.path[:0] = [str(project), os.environ["FLOWER_OFFICIAL"]]
    from kaggle_evaluation.gga import gga_inference_server as server

    original_load = server._load_agent
    events = Path(os.environ["FLOWER_EVENTS"]).with_name("batteries.jsonl")

    def observing(*args, **kwargs):
        participant = original_load(*args, **kwargs)
        cls = type(participant.dungeon)
        step = cls.step
        module = step.__globals__
        fallback = module["dungeon_direction"]
        changed = None

        def direction(cells, player, stairs, charge=None):
            nonlocal changed
            arrow = fallback(cells, player, stairs, charge)
            if charge is not None:
                original = fallback(cells, player, stairs)
                if original != arrow:
                    changed = dict(
                        ordinary=original,
                        proposed=arrow,
                        charge=charge,
                        player=player,
                        stairs=stairs,
                    )
            return arrow

        def decided(nav, obs, **kwargs):
            nonlocal changed
            changed = None
            action = step(nav, obs, **kwargs)
            if changed is not None:
                with events.open("a") as target:
                    print(
                        json.dumps(
                            dict(
                                frame=obs.frame,
                                **changed,
                                tool=action.tool,
                                issued=action.params,
                                floor=nav.last_scene[1]["floor"],
                            )
                        ),
                        file=target,
                    )
            return action

        module["dungeon_direction"] = direction
        cls.step = decided
        return participant

    server._load_agent = observing
    recorded = runpy.run_path(str(HERE.parent / "maze-flower-response/practice.py"))
    recorded["serve"]()


def main():
    project, official, _, output = (Path(arg).resolve() for arg in sys.argv[1:5])
    sys.path[:0] = [str(project), str(official), str(HERE.parent / "maze-next-floor")]
    import practice_notebook as practice
    import record_pair

    os.environ.update(
        FLOWER_PROJECT=str(project),
        FLOWER_OFFICIAL=str(official),
        FLOWER_EVENTS=str(output / "arrivals.jsonl"),
    )
    source = output / "batteries.jsonl"
    seen = 0
    through = -1
    recent = deque(maxlen=4)
    record = practice.Observations.record

    def observed(observer, log, packet, reply, elapsed_ms):
        nonlocal seen, through
        record(observer, log, packet, reply, elapsed_ms)
        frame = packet["frame"]
        recent.append((frame, packet["image"]))
        if source.is_file():
            with source.open() as stream:
                stream.seek(seen)
                for line in stream:
                    change = json.loads(line)
                    for stamp, jpeg in recent:
                        if change["frame"] - 8 <= stamp <= change["frame"]:
                            (output / f"battery-{stamp}.jpg").write_bytes(jpeg)
                    through = max(through, change["frame"] + 48)
                seen = stream.tell()
        if frame <= through:
            (output / f"battery-{frame}.jpg").write_bytes(packet["image"])

    practice.Observations.record = observed
    practice.__file__ = __file__
    record_pair.main()


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1].startswith("--serve"):
        serve()
    else:
        main()
