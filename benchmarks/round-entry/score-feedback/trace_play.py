"""Reconstruct timing choices from the contestant's real SDK packets and cross-check each peak."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
import sys


def by_motion(history):
    totals, samples = Counter(), Counter()
    for plan, active in history:
        totals[plan] += active
        samples[plan] += 1
    if not samples:
        return None
    return max(samples, key=lambda p: totals[p] / samples[p])


def trace(judge, root, card, modules):
    from panel import digest, read
    from readings import measure

    sys.path.insert(0, str(modules))
    from agent import Agent
    from gga.protocol import Observation, ToolSpec

    assert digest(Path(sys.modules["agent"].__file__)) == card["agent"]
    agent = Agent()
    frames = [key for p in read(root / "pictures.json") for _, key in p["recent"]]

    def number(tick):
        pin = frames[tick - 1]
        raw = (root / "pictures" / (pin + ".jpg")).read_bytes()
        assert sha256(raw).hexdigest() == pin
        return judge.read_score(raw)[0]

    def evidence(tick, value):
        if tick is None:
            return None
        samples = [number(tick - 1), number(tick)]
        return dict(frame=tick, value=value, referee=samples, agrees=samples == [value, value])

    stream = judge.camera(root, card["steps"], judge.serialize)
    presses, attempts = [], []
    current = last = None
    count = 0
    for row, _, packet, catalog, _ in stream:
        obs = Observation(**packet)
        reply = agent.step(obs, [ToolSpec(**item) for item in catalog])
        assert not reply.meta.get("error") and (reply.tool, reply.params) == (row["tool"], row["params"])
        state = getattr(agent.unfamiliar, "timing", None)
        count += 1
        if state is None:
            continue
        if reply.tool == "press_key":
            presses.append(dict(sent=obs.frame, hold_ms=reply.params["hold_ms"],
                                purpose="play" if state.plan else "retry" if presses else "start"))
        if state.plan is None:
            continue
        if state.launch != last:
            if current and state.count > current["confirmed"]:
                plan, active = state.history[-1]
                assert list(plan) == current["plan"]
                current["active_frames"] = active
                current["committed"] = obs.frame
            motion = by_motion(state.history)
            current = dict(launch=state.launch, choice=obs.frame, confirmed=state.count, plan=list(state.plan),
                           scores=[dict(plan=list(p), peak=v) for p, v in state.scores.items()],
                           longest_mean=list(motion) if motion else None, zero=None, peak=None)
            attempts.append(current)
            last = state.launch
        if state.points:
            score = state.points
            if score.zero and not current["zero"]:
                assert score.zero >= state.launch + 2
                current["zero"] = evidence(score.zero, 0)
            if score.at and (not current["peak"] or score.at != current["peak"]["frame"]):
                assert state.launch < score.zero <= score.at <= obs.frame
                current["peak"] = evidence(score.at, score.peak)
    assert count == card["steps"]
    report = dict(replies=count, active=state is not None, schedules=attempts, presses=presses)
    if state is not None:
        assert len(presses) == card["calls"].get("press_key", 0)
        assert sum("committed" in life for life in attempts) == state.count
        report.update(interrupted=state.interrupted, confirmed=state.count)
    report["digits"] = measure(root, card, judge.read_score)
    return report
