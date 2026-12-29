"""Recompute visible activity and rhythm choices with the measured player and original SDK packets."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from panel import digest


def timings(judge, folder, card, modules):
    sys.path.insert(0, str(modules))
    from agent import Agent
    from gga.protocol import Observation, ToolSpec

    assert digest(Path(sys.modules["agent"].__file__)) == card["agent"]
    player = Agent()
    steps = card["steps"]
    events, presses, changes = [], [], []
    current = previous = None
    camera = judge.camera(folder, steps, judge.serialize)
    for turn, _, packet, catalog, _ in camera:
        obs = Observation(**packet)
        reply = player.step(obs, [ToolSpec(**item) for item in catalog])
        assert not reply.meta.get("error")
        assert (reply.tool, reply.params) == (turn["tool"], turn["params"])
        state = getattr(player.unfamiliar, "timing", None)
        if state is None:
            continue
        if state.last_change != previous:
            changes.append(state.last_change)
            previous = state.last_change
        if state.plan and state.launch != current:
            current = state.launch
            interval, down = state.plan
            last = None
            if state.count and (not events or events[-1]["confirmed"] < state.count):
                rhythm, frames = state.history[-1]
                last = dict(period_ms=rhythm[0] * 50, down_ms=rhythm[1] * 50, active_frames=frames)
            events.append(dict(frame=obs.frame, delivered_start=current, confirmed=state.count, previous=last,
                               period_ms=interval * 50, down_ms=down * 50))
        if reply.tool == "press_key":
            presses.append(dict(sent=obs.frame, hold_ms=reply.params["hold_ms"],
                                purpose="play" if state.plan else "start" if not presses else "retry"))
    if state is None:
        return dict(recognized=False, replies=steps)
    assert len(presses) == card["calls"].get("press_key", 0)
    return dict(recognized=True, replies=steps, interrupted=state.interrupted, changes=changes,
                confirmed=state.count, rhythms=events, presses=presses)
