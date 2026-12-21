"""Reconcile three frozen notebooks from their delivered pictures and action receipts."""

import argparse
from hashlib import sha256
from io import BytesIO
import json

from PIL import Image
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
PREVIOUS = HERE.parent
sys.path.insert(0, str(PREVIOUS))
from score import Court, episode, read, score
from component_audit import locate_component
from contacts import measure
from camera import RailCamera

E = ((1216, 768), "2026-12-17", "paddle-command-clock-dec17")
ROLES = ("installed", "research", "trial")


class RegisteredCourt(Court):
    def __init__(self, folder, notebook, layout, *, case):
        data = (folder / "opening.jpg").read_bytes()
        with Image.open(BytesIO(data)) as opening:
            self.camera = RailCamera.read(opening)
        super().__init__(folder, notebook, layout, case=case)
        assert sha256(data).hexdigest() == self.opening
        self.offset = None

    def image(self, key):
        with Image.open(BytesIO(self.images[key])) as image:
            assert image.size == self.viewport
            return self.camera.apply(image)


def game(layout, role):
    ids = read(HERE / "identity.json")
    if layout != "E" and role != "trial":
        return episode(
            layout,
            "installed" if role == "installed" else "trial",
            PREVIOUS / "enclosed-paddle",
        )
    digest = {
        "installed": ids["selected"],
        "research": ids["parent"],
        "trial": ids["candidate"],
    }[role]
    cls = RegisteredCourt if layout == "E" else Court
    return cls(
        HERE / (layout + "-" + role), digest, layout, case=E if layout == "E" else None
    )


def facts(layout, role):
    actual = game(layout, role)
    outcome = score(actual)
    if layout == "E":
        outcome["camera_registration"] = actual.camera.receipt()
    audited = measure(actual, locate_component)["events"]
    lives = [n["count"] for n in outcome["spare_paddle_icons"]]
    outcome.update(
        life_losses=sum(max(0, a - b) for a, b in zip(lives, lives[1:])),
        audited_returns=sum(event["kind"] == "return" for event in audited),
        audited_misses=sum(event["kind"] == "miss" for event in audited),
        audited_events=audited,
    )
    return outcome


def compare(layout):
    sides = {role: facts(layout, role) for role in ROLES}
    for key in ("seed", "opening", "viewport"):
        assert (
            sides["installed"][key] == sides["research"][key] == sides["trial"][key]
        ), (layout, key)
    baseline, research, trial = (sides[role] for role in ROLES)
    requirements = dict(
        four_returns=trial["returns"] >= 4,
        two_more_than_installed=trial["returns"] >= baseline["returns"] + 2,
        no_extra_misses=trial["misses"] <= baseline["misses"],
        complete=all(
            s["decisions"] == 149 and not s["missing_decision_frames"]
            for s in sides.values()
        ),
    )
    if layout == "D":
        requirements["fewer_life_losses_than_research"] = (
            trial["life_losses"] < research["life_losses"]
        )
    return dict(
        players=sides, requirements=requirements, qualifies=all(requirements.values())
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--case", choices=list("ABCDE"))
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    result = {layout: compare(layout) for layout in (args.case or "ABCDE")}
    if args.check:
        stored = read(HERE / "outcomes.json")
        assert all(stored[k] == v for k, v in result.items()), (
            "Published scorecards differ"
        )
    print(json.dumps(result, indent=2))
