"""Exercise millisecond rounding and both decision clocks with the organizer's rules."""

import argparse
from hashlib import sha256
import inspect
import json
import math
from pathlib import Path
import sys
from practice_grid import gap_evidence

HERE = Path(__file__).resolve().parent


def check(official=None):
    foundation = json.loads((HERE / "foundation.json").read_bytes())["organizer"]
    if official:
        assert (
            sha256((official / "gga/game.py").read_bytes()).hexdigest()
            == foundation["game"]
        )
        assert (
            sha256((official / "gga/lockstep.py").read_bytes()).hexdigest()
            == foundation["clock"]
        )
        sys.path.insert(0, str(official))
        from gga.game import counted_frame, effect_point

        assert all(
            inspect.getsource(fn).strip() == foundation["rules"][fn.__name__].strip()
            for fn in (counted_frame, effect_point)
        )
    else:
        def counted_frame(rendered, handed, elapsed, rate):
            return max(rendered, handed + math.floor(elapsed * rate))

        def effect_point(received, last_boundary, grid):
            return max(received // grid, last_boundary) + 1

    cases = budgets = rounding = 0
    for fps in (12, 20, 30, 60):
        for cadence in (2, 4, 6):
            start = cadence * 10
            for handout in range(start, start + cadence + 1):
                for run in range(handout, start + 2 * cadence + 1):
                    for frames in (0, 1, 2, 3, 4, 6, 9, 12, 20):
                        for offset in (-0.000501, -0.000490, 0, 0.000490, 0.000501):
                            elapsed = max(0, frames / fps + offset)
                            counted = counted_frame(run, handout, elapsed, fps)
                            end = cadence * effect_point(
                                counted, run // cadence, cadence
                            )
                            if end <= start + cadence:
                                continue
                            previous = dict(frame=start, tool="skip", fps=fps)
                            r = dict(
                                tool="skip",
                                ok=True,
                                frame=end,
                                run_frame=run,
                                received_frame=counted,
                                wall_latency_s=round(elapsed, 3),
                            )
                            v = gap_evidence(
                                previous, dict(frame=end, previous=r, fps=fps), cadence
                            )
                            points = list(range(start + cadence, end, cadence))
                            assert v["already_rendered"] == sum(
                                k <= run for k in points
                            )
                            assert v["wall_clock_only"] == sum(
                                run < k <= counted for k in points
                            )
                            assert v["unresolved"] == 0
                            if counted > run:
                                low, high = v["handout_frame_range"]
                                assert low <= handout <= high
                                first, last = v["wall_limit_ms_range"]
                                assert (
                                    first - 1e-8
                                    <= max(0, (start + cadence - handout) * 1000 / fps)
                                    <= last + 1e-8
                                )
                                budgets += 1
                                rounding += low != high
                            cases += 1
    assert cases and budgets and rounding
    return dict(gaps=cases, wall_anchors=budgets, ambiguous_handouts=rounding)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--official", type=Path)
    print(json.dumps(check(p.parse_args().official), indent=2))
