"""Replay complete organizer packets and separate actual two-refill replies from ordinary moves."""

import json
import sys
from argparse import ArgumentParser
from contextlib import ExitStack
from hashlib import sha256
from pathlib import Path
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "refill-reach"))
from reach import CATALOG, load_packets


def read(path):
    return json.loads(path.read_bytes())


def scan(race, agent, *, exact, diagnostic=(), detail=False):
    driver = agent.Agent()
    events = []
    differences = []
    catalog = None
    original = agent.paired_refill_directions
    match_pair = agent.moving_refill_pair
    photographed = []
    pair_tests = 0

    def observed_pair(*args):
        nonlocal pair_tests
        pair_tests += 1
        pair = match_pair(*args)
        if pair:
            photographed.append(obs.frame)
        return pair

    def watched(scroll, prior, colors, fringe, player, obs, speed):
        continued = scroll.refill_trip is not None
        reply = original(scroll, prior, colors, fringe, player, obs, speed)
        if reply is not None:
            events.append(
                {
                    "frame": obs.frame,
                    "image": sha256(obs.image).hexdigest(),
                    "continued": continued,
                    "car": list(player),
                    "speed": speed,
                    "directions": list(reply),
                }
            )
            if detail and not continued:
                stripe = agent.scoring_stripe_center(colors.line)
                boxes = match_pair(
                    colors.pickups, prior[3], speed, obs.info["grid_frames"], stripe
                )
                events[-1]["squares"] = [list(box) for box in boxes]
        return reply

    with ExitStack() as stack:
        stack.enter_context(patch.object(agent, "paired_refill_directions", watched))
        if detail:
            stack.enter_context(
                patch.object(agent, "moving_refill_pair", observed_pair)
            )
        turns = map(json.loads, (race / "turns.jsonl").read_bytes().splitlines())
        for (row, unpack), turn in zip(load_packets(race), turns, strict=True):
            obs = unpack()
            catalog = row.get(CATALOG, catalog)
            assert (obs.frame, row["image"]) == (turn["frame"], turn["image_sha256"])
            action = driver.step(obs, catalog)
            if [action.tool, action.params] != [turn["tool"], turn["params"]]:
                assert obs.frame in diagnostic or (
                    events and events[-1]["frame"] == obs.frame
                ), (obs.frame, race)
                differences.append(obs.frame)
    receipt = read(race / "practice.json")
    assert receipt["steps"] == 599
    if exact:
        assert not differences, (race, differences)
    result = {
        "seed": receipt["practice_racing_layout"]["seed"],
        "notebook": receipt["notebook_sha256"],
        "decisions": receipt["steps"],
        "events": events,
        "different": differences,
    }
    if detail:
        result["pair_tests"] = pair_tests
        result["aligned_pair_frames"] = photographed
    return result


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    for k in ("previous", "diagnostics", "trial", "kit", "output"):
        parser.add_argument(k, type=Path)
    parser.add_argument("--check", action="store_true")
    a = parser.parse_args()
    sys.path[:0] = [str(a.trial.resolve()), str(a.kit.resolve())]
    import agent

    data = {}
    for i in range(1, 9):
        n = "descent" + str(i)
        parent = a.previous / "roads" / n
        if not read(parent / "trial-audit.json")["complete"]:
            parent = a.previous / "repeat" / n
        data[n] = scan(parent / (n + "-trial"), agent, exact=False)
        print(n, data[n]["different"], flush=True)
    for case in ("first-trailing", "second-trailing"):
        race = a.diagnostics / "first" / case / "descent2-player"
        pick = read(HERE.parent / "refill-reach/choices.json")[case]
        window = range(pick["frame"], pick["frame"] + 4 * len(pick["programs"]), 4)
        data[case] = scan(race, agent, exact=False, diagnostic=window)
        print(
            case,
            data[case]["different"],
            [e["frame"] for e in data[case]["events"]],
            flush=True,
        )
    if a.check:
        assert data == read(a.output)
    else:
        a.output.write_text(json.dumps(data, indent=2) + "\n")
