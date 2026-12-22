"""Count the scheduled reply boundaries before and after the last organizer frame."""
from decimal import Decimal


def reply_windows(episode, requested_seconds, applied):
    """Use the organizer's 20 Hz virtual clock and four-frame action interval.

    The first observation is at frame 4. Its earliest possible reply applies at 8.
    Drawn pictures, gateway steps and legal skip actions are distinct counters.
    """
    fps, interval = 20, 4
    requested_frames = requested_seconds * fps
    if type(requested_frames) is not int or requested_frames < 2 * interval:
        raise ValueError("Expected a stock episode duration in whole seconds")
    scheduled = requested_frames // interval - 1
    result = {"scheduled": scheduled}
    render = episode.get("render_stats") or {}
    elapsed, render_time = episode.get("elapsed_s"), render.get("game_s")
    if elapsed is None or render_time is None or elapsed != render_time:
        return {**result, "unavailable": "missing or inconsistent virtual clocks"}
    if type(elapsed) not in (int, float):
        return {**result, "unavailable": "invalid virtual clock"}
    frames = Decimal(str(elapsed)) * fps
    if not frames.is_finite() or frames != frames.to_integral_value() or not 0 <= frames <= requested_frames:
        return {**result, "unavailable": "virtual clock falls outside the stock frame grid"}
    final_frame = int(frames)
    reached = max(0, final_frame // interval - 1)
    result.update(final_frame=final_frame, reachable_slots=reached, slots_after_end=scheduled - reached)
    if type(applied) is not int or not 0 <= applied <= reached:
        return {**result, "unavailable": "missing or inconsistent applied-reply counter"}
    return {**result, "applied": applied, "unfilled_by_end": reached - applied}
