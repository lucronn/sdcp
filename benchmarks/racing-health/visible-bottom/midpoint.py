"""Change only one observed health reading while the selected driver supplies all history."""
from argparse import ArgumentParser
from collections import Counter
from copy import deepcopy
from functools import partial
from hashlib import sha256
import json
from pathlib import Path
import sys
from unittest.mock import patch
from zipfile import Path as CameraPath

from outline_audit import (BASE, HERE, ORIGINAL, PREVIOUS, camera_turns, inspect_change,
                           load_policy, paired_cameras, read)


def decision(driver, request, tools):
    from gga.protocol import Observation

    action = driver.step(Observation(**request), tools)
    return [action.tool, action.params]


def alternatives(prefix, request, tools, before, after, selected, reader, expected):
    """Drop the copied driver after each decision. Only the original advances to the next turn."""
    change = inspect_change(request["image"], before, after)
    first, last = change["filled"]
    assert before[2] == first / 143 and after[2] == last / 143 and first - last == 11

    def isolated(count):
        calls = 0

        def substitute(ink, filled, near=None):
            nonlocal calls
            assert reader(ink, filled, near) == before
            calls += 1
            return (*before[:2], count / 143)

        with patch.object(selected, "track_player", substitute):
            result = decision(deepcopy(prefix), request, tools)
        assert calls == 1
        return result

    assert isolated(first) == expected
    full = isolated(last)
    row = dict(edge=change["edge"], filled=first, selected=expected, full=full)
    if change["edge"] == "midpoint":
        half = isolated((first + last) / 2)
        row["half"] = half
        if half == expected:
            row["half_choice"] = "selected"
        elif half == full:
            row["half_choice"] = "full"
        else:
            row["half_choice"] = "other"
    return row


def replay(folder, selected, candidate, notebook):
    from kaggle_evaluation.core.relay import Client

    assert read(folder / "practice.json")["notebook_sha256"] == notebook
    driver = selected.Agent()
    reader = selected.track_player
    changes = []

    def measure(ink, filled, near=None):
        before = reader(ink, filled, near)
        after = candidate.track_player(ink, filled, near)
        if before != after:
            assert before is not None and after is not None and before[:2] == after[:2]
            changes.append((before, after))
        return before

    rows = []
    requests = 0
    serialize = partial(Client.serialize_request, None)
    with patch.object(selected, "track_player", measure):
        for turn, context, request, tools, _ in camera_turns(folder, 2999, serialize):
            requests += 1
            assert request["frame"] == requests * 4
            assert sha256(request["image"]).hexdigest() == turn["image_sha256"]
            changes.clear()
            prefix = deepcopy(driver)
            expected = [turn["tool"], turn["params"]]
            assert decision(driver, request, tools) == expected
            if not changes:
                continue
            (before, after), = changes
            row = alternatives(prefix, request, tools, before, after, selected, reader, expected)
            rows.append(dict(frame=request["frame"], image=turn["image_sha256"],
                             request=context["wire_sha256"], **row))
    assert requests == 2999
    return rows


def summarize(rows):
    direct = [row for row in rows if row["full"] != row["selected"]]
    midpoint = [row for row in rows if "half" in row]
    half_changes = [row for row in midpoint if row["half"] != row["selected"]]
    overlap = [row for row in direct if "half" in row]
    distribution = Counter(row["filled"] for row in direct)
    return dict(readings=len(rows), full_changes=len(direct), midpoint_readings=len(midpoint),
                half_changes=len(half_changes),
                half_only=sum(row["selected"] == row["full"] for row in half_changes),
                direct_by_edge=Counter(row["edge"] for row in direct),
                half_choice_on_direct=Counter(row["half_choice"] for row in overlap),
                original_fill_on_direct=dict(sorted(distribution.items())))


def audit(selected_path, trial_path, kit):
    sys.path[:0] = [str(selected_path), str(kit)]
    import agent

    original = HERE / "outline-results.json"
    reference = read(original)
    pins = read(BASE / "package.json")
    trial_pins = read(HERE / "package.json")
    assert pins["notebook"] == reference["selected"] and trial_pins["notebook"] == reference["trial"]
    assert sha256(Path(agent.__file__).read_bytes()).hexdigest() == pins["agent"]
    assert sha256((trial_path / "agent.py").read_bytes()).hexdigest() == trial_pins["agent"]
    candidate = load_policy("visible_bottom_driver", trial_path)
    cases = {}
    all_rows = []
    for name, old in reference["cases"].items():
        results = ORIGINAL if name == "crash" else PREVIOUS / "results"
        metadata = read(results / name / "off_line-archive.json")
        assert metadata["sha256"] == old["archive"]
        with paired_cameras(metadata) as archive:
            folder = CameraPath(archive, at="selected/off_line/")
            rows = replay(folder, agent, candidate, pins["notebook"])
        counts = old["counts"]
        assert counts["requests"] == 2999 and len(rows) == counts["shifted_up"]
        labels = Counter(row["edge"] for row in rows)
        for edge in ("confirmed", "midpoint", "contradicted", "unsupported"):
            assert labels[edge] == counts[edge]
        direct = [row for row in rows if row["full"] != row["selected"]]
        first = direct[0] if direct else None
        cases[name] = dict(requests=counts["requests"], **summarize(rows),
                           first_changed_reply=first, direct_frames=[r["frame"] for r in direct],
                           half_changed_frames=[r["frame"] for r in rows if r.get("half", r["selected"]) != r["selected"]])
        print(name, len(rows), len(direct), file=sys.stderr, flush=True)
        all_rows.extend(rows)
    requests = sum(case["requests"] for case in cases.values())
    assert requests == reference["total"]["requests"] == 17994
    assert len(all_rows) == reference["total"]["shifted_up"] == 146
    return dict(outline_sha256=sha256(original.read_bytes()).hexdigest(),
                fill_denominator=143, full_decrease=11, midpoint_decrease=5.5,
                total=dict(requests=requests, **summarize(all_rows)), cases=cases)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    for arg in ("selected", "trial", "kit"):
        parser.add_argument(arg, type=Path)
    args = parser.parse_args()
    result = audit(args.selected.resolve(), args.trial.resolve(), args.kit.resolve())
    print(json.dumps(result, indent=2))
