"""Replay the published launch and score-direction panels on an installed player."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import sys


PREVIOUS = "b5ab493d4e79a3deb5aac0bb447e02d74e2be316c339bc48bdcbd2845cf0a35d"
IDLE = dict(action=["skip", {}], policy=None)


def launches(step, request, inspect, forms, goals, previous):
    assert len(forms) == 6 and len(goals) == 48 and sum(row["launch"] for row in goals) == 24
    for form in forms:
        neutral = inspect(step, request, form["controls"], request[0]["info"]["description"])
        assert neutral == form["expected"], (form, neutral)

    results, lost = [], []
    false_retries = 0
    for goal, old in zip(goals, previous, strict=True):
        assert all(old[key] == value for key, value in goal.items())
        responses = []
        passed = True
        for form in forms:
            actual = inspect(step, request, form["controls"], goal["description"])
            expected = form["expected"] if goal["launch"] else IDLE
            responses.append(actual)
            if actual != expected:
                passed = False
            if actual["policy"] == "retry" and expected["policy"] != "retry":
                false_retries += 1
        results.append(dict(goal, passed=passed, responses=responses))
        if goal["launch"] and old["passed"] and not passed:
            lost.append(goal["id"])
    return dict(positive=sum(row["passed"] and row["launch"] for row in results),
                negative=sum(row["passed"] and not row["launch"] for row in results),
                false_retries=false_retries, lost=lost, results=results)


def incomplete_cases(step, request, briefs, forms):
    packet, tools = request
    without_key = [tool for tool in tools if tool.name != "press_key"]
    cases = (
        ("frames", tools, dict(frames=packet["frames"][1:])),
        ("tool", without_key, {}),
        ("held", tools, dict(held=dict(packet["held"], keys=["Space"]))),
        ("busy", tools, dict(program_left_s=.4)),
    )
    results = []
    for index, form in enumerate(forms):
        for name, catalog, changes in cases:
            actual = briefs["inspect"](step, (packet, catalog), form["controls"], briefs["PLAY"][1], **changes)
            results.append(dict(form=index, case=name, **actual))
    return results


def score_directions(step, request, intent, controls, goals, previous):
    from agent import Agent

    grade = intent["grade"]
    assert grade(goals, previous) == dict(positive=20, ordinary=21, incorrect=0)
    results, lost = [], []
    for goal, old in zip(goals, previous, strict=True):
        player = Agent()
        info = dict(request[0]["info"], description=goal["description"], controls=controls)
        action = step(player, request, controls, info=info)
        mode = getattr(player.unfamiliar, "timing", None)
        scoring = mode.scoring if mode else None
        results.append(dict(id=goal["id"], action=action, scoring=scoring))
        if old["action"] == intent["START"] and old["scoring"] is goal["maximize"]:
            if action != intent["START"] or scoring is not goal["maximize"]:
                lost.append(goal["id"])
    return dict(directions=grade(goals, results), lost_directions=lost, direction_results=results)


def evaluate(args):
    rounds = args.benchmarks / "round-entry"
    digests = {}

    def pinned(name, pin):
        path = rounds / name
        data = path.read_bytes()
        assert sha256(data).hexdigest() == pin, path
        digests[name] = pin
        if path.suffix == ".py":
            return run_path(str(path))
        return json.loads(data)

    outcome = pinned("score-intent/outcome.json", PREVIOUS)
    lock = pinned("score-intent/freeze.json", outcome["freeze"])
    held = pinned("score-intent/held-candidate.json", outcome["held"]["candidate"])
    prior = pinned("score-intent/intent-candidate.json", outcome["direction_reports"]["candidate"])
    assert held["player"] == prior["player"] == lock["players"]["candidate"]
    assert prior["objectives"] == lock["intent"]
    goals = pinned("scoring-conditions/objectives.json", lock["objectives"])
    directions = pinned("score-intent/intent.json", lock["intent"])
    briefs = pinned("scoring-conditions/briefs.py", lock["scripts"]["briefs.py"])
    intent = pinned("score-intent/intent.py", lock["scripts"]["intent.py"])
    assert briefs["OPENING"] == intent["OPENING"] and intent["SOURCE"] == lock["source"]
    opening = pinned("single-opening/opening.py", briefs["OPENING"])
    source = pinned("one-key/registration.json", intent["SOURCE"])
    controls = source["games"]["descents"]["registry"]["controls"]
    assert controls == prior["controls"]

    opening["installed"](args)
    tracks, camera = opening["cameras"](args.benchmarks)
    assert camera == held["camera"] == prior["camera"]
    step, request = opening["step"], tracks["once"][0]
    forms = held["forms"]
    panel = launches(step, request, briefs["inspect"], forms, goals, held["results"])
    cases = incomplete_cases(step, request, briefs, forms)
    incomplete = sum(row["action"] == IDLE["action"] for row in cases)
    scores = score_directions(step, request, intent, controls, directions, prior["results"])
    counts = scores["directions"]
    passed = (panel["positive"] >= 22 and not panel["lost"] and panel["negative"] == 24
              and panel["false_retries"] == 0 and incomplete == 24
              and counts["positive"] >= 20 and counts["ordinary"] >= 21
              and counts["incorrect"] == 0 and not scores["lost_directions"])
    return dict(player=args.pin, passed=passed, camera=camera, digests=digests,
                forms=forms, controls=controls, incomplete=incomplete, incomplete_results=cases,
                **panel, **scores)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__, allow_abbrev=False)
    for key in ("benchmarks", "kit", "build"):
        cli.add_argument(key, type=lambda path: Path(path).resolve())
    cli.add_argument("pin")
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Use python -I -B with assertions enabled")
    print(json.dumps(evaluate(cli.parse_args()), indent=2, allow_nan=False))
