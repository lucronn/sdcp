"""Reconcile public action receipts with the organizer's fixed decision grid."""

from fractions import Fraction
import math


def clock_number(value):
    return (
        type(value) in (int, float)
        and value >= 0
        and (type(value) is int or math.isfinite(value))
    )


def gap_evidence(previous, turn, cadence):
    start, stop = previous["frame"], turn["frame"]
    missing = (stop - start) // cadence - 1
    result = dict(
        issued_frame=start,
        next_frame=stop,
        already_rendered=0,
        wall_clock_only=0,
        unresolved=missing,
    )
    r = turn.get("previous")
    if (
        not isinstance(r, dict)
        or r.get("frame") != stop
        or r.get("ok") is not True
        or not isinstance(previous.get("tool"), str)
        or r.get("tool") != previous["tool"]
        or any(r.get(k) for k in ("error", "notice", "replaced", "dropped"))
    ):
        return result
    run, counted = r.get("run_frame"), r.get("received_frame")
    if (
        type(run) is not int
        or type(counted) is not int
        or not start <= run <= counted < stop
    ):
        return result
    by_render = (run - start) // cadence
    by_clock = (counted - start) // cadence - by_render
    latency = r.get("wall_latency_s")
    usable_clock = clock_number(latency)
    fps = previous.get("fps")
    rate_known = clock_number(fps) and 0 < fps <= 240 and turn.get("fps") == fps
    if usable_clock and rate_known:
        # The organizer rounds the displayed latency to the nearest millisecond.
        rate, elapsed = Fraction(str(fps)), Fraction(str(latency))
        half_ms = Fraction(1, 2000)
        advance_min = math.floor(max(0, elapsed - half_ms) * rate)
        advance_max = math.floor((elapsed + half_ms) * rate)
        if counted < start + advance_min:
            return result
        if counted > run:
            low, high = (
                max(start, counted - advance_max),
                min(run, counted - advance_min),
            )
            if low > high:
                return result
            result["handout_frame_range"] = [low, high]
            result["wall_limit_ms_range"] = [
                float(1000 * max(0, start + cadence - frame) / rate)
                for frame in (high, low)
            ]
    if not usable_clock:
        by_clock = 0
    result.update(
        run_frame=run,
        received_frame=counted,
        wall_latency_s=latency if usable_clock else None,
        already_rendered=by_render,
        wall_clock_only=by_clock,
        unresolved=missing - by_render - by_clock,
    )
    return result


def decision_grid(turns):
    """Count opportunities between the first and last observed public grid points."""
    if len(turns) < 2:
        return None
    cadence = turns[0].get("grid_frames")
    if type(cadence) is not int or cadence <= 0:
        return None
    missing = timed = gaps = 0
    examples = []
    reasons = {key: 0 for key in ("already_rendered", "wall_clock_only", "unresolved")}
    evidence = []
    previous = None
    for turn in turns:
        frame = turn.get("frame")
        grid = turn.get("grid_frames")
        if (
            type(frame) is not int
            or frame < 0
            or frame % cadence
            or type(grid) is not int
            or grid != cadence
        ):
            return None
        if previous is not None:
            distance = frame - previous["frame"]
            if distance <= 0:
                return None
            if distance > cadence:
                count = distance // cadence - 1
                missing += count
                gaps += 1
                start, end = previous["frame"] + cadence, frame - cadence
                receipt = turn.get("previous")
                received = (
                    receipt.get("received_frame") if isinstance(receipt, dict) else None
                )
                confirmed = (
                    type(received) is int
                    and end <= received <= frame
                    and receipt.get("frame") == frame
                    and receipt.get("ok") is True
                    and isinstance(previous.get("tool"), str)
                    and receipt.get("tool") == previous["tool"]
                    and not any(
                        receipt.get(k)
                        for k in ("error", "dropped", "replaced", "notice")
                    )
                )
                if confirmed:
                    timed += count
                reading = gap_evidence(previous, turn, cadence)
                for key in reasons:
                    reasons[key] += reading[key]
                if len(examples) < 8:
                    evidence.append(reading)
                    examples.append(
                        dict(
                            first_frame=start,
                            last_frame=end,
                            reply_received_frame=received if confirmed else None,
                        )
                    )
        previous = turn
    return dict(
        first_frame=turns[0]["frame"],
        last_frame=turns[-1]["frame"],
        grid_frames=cadence,
        observed_points=len(turns),
        unobserved_points=missing,
        gaps=gaps,
        unobserved_with_timed_reply=timed,
        examples=examples,
        missed_points=reasons,
        gap_receipts=evidence,
    )
