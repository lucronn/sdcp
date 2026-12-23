"""Build the two registered controls, their second-turn probes and the selected controls."""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
HEALTH = HERE.parent
PRIOR = HEALTH / "first-contact-on-restart"
PINS = HEALTH / "paired-refill-route"
sys.path.insert(0, str(HEALTH / "right-turn-clearance"))
from race import read
from registered_reply import registered_intervention, registered_main

CASES = (
    "left-first",
    "up-first",
    "left-fifth",
    "up-fifth",
    "selected-target",
    "selected-clean",
    "camera-target",
    "camera-clean",
)
FRESH = read(HERE / "fresh-roads.json")
FRESH_CASES = tuple(
    role + "-" + road for road in FRESH for role in ("selected", "camera")
)


def course(case):
    road = case.split("-")[1]
    if road in FRESH:
        return road, FRESH[road]
    return ("descent1", 160215) if case.endswith("-clean") else ("pair14", 507116)


def intervention(case):
    kind, life = case.split("-")
    if kind == "selected":
        return ""
    if kind == "camera":
        planner = (HEALTH / "refill-reach/pictured_escape.py").read_text()
        driver = (HERE / "camera_driver.py").read_text()
        return "\n\n" + planner + "\n\n" + driver
    source = registered_intervention(PRIOR, "escape-" + life)
    if kind == "left":
        return source
    assert kind == "up"
    target = read(PRIOR / "life-openings.json")["next_decision_after_left"][life]
    assert target["selected"] == [["ArrowRight"]] * 4
    assert target["routes"]["free_after_queue"]["path"][4:8] == [3] * 4
    return (
        source
        + f"""
_first_escape_step = Agent.step

def _hold_escape_step(self, obs, tools):
    ordinary = _first_escape_step(self, obs, tools)
    if obs.frame == {target["frame"]} and _timing_picture(obs.image).hexdigest() == {target["image"]!r}:
        from gga.protocol import Action
        assert ordinary.tool == 'sequence' and ordinary.params['steps'] == race_key_steps([['ArrowRight']] * 4)
        return Action('sequence', {{'steps': race_key_steps([['ArrowUp']] * 4)}})
    return ordinary

Agent.step = _hold_escape_step
"""
    )


if __name__ == "__main__":
    registered_main(
        HERE,
        "pair14",
        507116,
        CASES + FRESH_CASES,
        PINS,
        __file__,
        intervention=intervention,
        course=course,
    )
