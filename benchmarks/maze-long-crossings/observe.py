"""Save the original decision pictures during each live remembered crossing."""

import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "maze-harvest-memory"))
import record as history_record


def main():
    project, official, _, out = (Path(x).resolve() for x in sys.argv[1:5])
    sys.path[:0] = [str(project), str(official), str(HERE.parent / "maze-next-floor")]
    import practice_notebook as practice
    import record_pair

    practice.__file__ = __file__
    log = out / "harvest.jsonl"
    os.environ.update(
        SDCP_HARVEST_PROJECT=str(project),
        SDCP_HARVEST_OFFICIAL=str(official),
        SDCP_HARVEST_LOG=str(log),
    )
    original = practice.Observations.record
    position = 0
    starts = {}
    current_floor = None
    floor_start = None

    def observe(observer, output, packet, reply, elapsed):
        nonlocal position, current_floor, floor_start
        original(observer, output, packet, reply, elapsed)
        f = packet["frame"]
        keep = False
        if log.exists():
            with log.open() as stream:
                stream.seek(position)
                for line in stream:
                    event = json.loads(line)
                    if event["kind"] == "begin":
                        start = event["frame"]
                        steps = len(event["plan"])
                        starts[start] = steps
                        keep |= start == f
                    else:
                        keep |= event["frame"] == f and event["remaining_after"] == 0
                position = stream.tell()
        # Intermediate samples show a crossing in progress. Each frame stays linked to its received JPEG.
        for start, steps in list(starts.items()):
            offset = f - start
            if offset > 4 * (steps - 1):
                del starts[start]
            elif (
                offset in (4, 8, 20, 40)
                or offset % (4 * 8) == 0
                or offset == 4 * (steps - 1)
            ):
                keep = True
        if observer.last_hud and observer.last_hud[1]["frame"] == f:
            floor = observer.last_hud[1]["floor"]
            if floor != current_floor:
                current_floor, floor_start = floor, f
            if (
                sys.argv[6] == "2026-04-17"
                and floor == 6
                and f - floor_start in (0, 4, 8)
            ):
                keep = True
        if keep:
            (out / f"divergence-{f}.jpg").write_bytes(packet["image"])

    practice.Observations.record = observe
    record_pair.main()


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1].startswith("--serve"):
        history_record.serve()
    else:
        main()
