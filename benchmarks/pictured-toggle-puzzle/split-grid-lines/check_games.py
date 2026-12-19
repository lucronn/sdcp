"""Verify the three registered five-by-five games and their prospective predictions."""
from hashlib import sha256
import json
from pathlib import Path
import sys

from check_borders import load_trial, source
from split_lines import PREVIOUS

sys.path.insert(0, str(PREVIOUS))
from check_outcomes import board_state, check_case, check_predictions, compare_printed_openings, opening

HERE = Path(__file__).resolve().parent


def check():
    protocol = json.loads((HERE / "protocol.json").read_bytes())
    identity = json.loads((HERE / "identity.json").read_bytes())
    original = json.loads((HERE.parent / "protocol.json").read_bytes())
    selected = json.loads((HERE.parent / "identity.json").read_bytes())
    reader = load_trial().TogglePuzzle
    labels = json.loads((HERE / "status-reads.json").read_bytes())
    report = {}
    for tag, fixture in zip(protocol["order"], protocol["repeat"] + protocol["fresh"], strict=True):
        folder = HERE / tag
        run = check_case(folder, 5, original, identity, fixture=fixture, controller=reader)
        state = board_state(opening(folder), 5)
        run["lit_at_open"] = [cell for cell in range(25) if state & (1 << cell)]
        label = labels[tag]
        assert sha256((folder / "status-after.png").read_bytes()).hexdigest() == label["sha256"]
        assert label["moves"] == run["clicks"] and label["completed"] == run["met_target"]
        run["predictions"] = check_predictions(folder, 5)
        baseline = json.loads((folder / "selected-replay.json").read_bytes())
        assert baseline["agent_sha256"] == selected["parent_agent"] and baseline["module_sha256"] is None
        assert baseline["opening"] and baseline["click_requests"] == 0
        run["selected_opening_actions"] = [decision[1] for decision in baseline["opening"]]
        if tag == "repeat5":
            run["opening_comparison"] = compare_printed_openings(PREVIOUS / "fresh5", folder, 5)
            old_opening = next(source(PREVIOUS / "fresh5"))[2]["image"]
            new_opening = next(source(folder))[2]["image"]
            run["opening_comparison"]["identical_jpeg"] = old_opening == new_opening
            old = json.loads((PREVIOUS / "results.json").read_bytes())["fresh5"]
            run["previous_result"] = {"clicks": old["clicks"], "final_lit": old["final_lit"]}
        report[tag] = run
    assert len({tuple(v["lit_at_open"]) for v in report.values()}) == len(report)
    return report


if __name__ == "__main__":
    print(json.dumps(check(), indent=2))
