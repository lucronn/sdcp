"""Replay complete organizer packets and separate actual two-refill replies from ordinary moves."""

from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import sys
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "refill-reach"))
from reach import CATALOG, load_packets


def read(path):
    return json.loads(path.read_bytes())


def scan(race, agent, *, exact, diagnostic=()):
    driver = agent.Agent()
    events = []
    differences = []
    catalog = None
    original = agent.paired_refill_directions

    def watched(scroll, prior, colors, fringe, player, obs, speed):
        continued = scroll.refill_trip is not None
        reply = original(scroll, prior, colors, fringe, player, obs, speed)
        if reply is not None:
            events.append(
                dict(
                    frame=obs.frame,
                    image=sha256(obs.image).hexdigest(),
                    continued=continued,
                    car=list(player),
                    speed=speed,
                    directions=list(reply),
                )
            )
        return reply

    with patch.object(agent, "paired_refill_directions", watched):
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
    return dict(
        seed=receipt["practice_racing_layout"]["seed"],
        notebook=receipt["notebook_sha256"],
        decisions=receipt["steps"],
        events=events,
        different=differences,
    )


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
