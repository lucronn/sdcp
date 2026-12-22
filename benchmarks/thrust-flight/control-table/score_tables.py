"""Read photographed gates, documented key choices, held states and organizer receipts."""

from collections import Counter
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
FLIGHT = HERE.parent
PINS = json.loads((HERE / "protocol.json").read_bytes())
NAMES = ("B-released", "B-trial", "E-trial", "E-released", "P-trial")
sys.path.insert(0, str(FLIGHT))
sys.path.insert(0, str(FLIGHT / "pictured-retry"))
sys.path.insert(0, str(FLIGHT.parent / "crate-pushing/goal-check"))
from compare import commands, differences
from measure_retry import compare_until
from referee import check
from roster import compare_circuits, read_circuit


def read(path):
    return json.loads(path.read_bytes())


def clock_clean(record):
    return not any(
        record["render_stats"][k]
        for k in (
            "input_timeouts",
            "hangs",
            "relaunch_reasons",
            "reader_lost",
            "observer_failures",
            "wall_capped_s",
        )
    )


def control_receipts(folder, hold):
    rows = commands(folder)
    pictures = read(folder / "pictures.json")
    actions = Counter()
    first = {}
    bad = []
    allowed = {("press_key", "Space"), ("key_down", hold), ("key_up", hold)}
    for i, row in enumerate(rows):
        tool = row["tool"]
        key = row["params"].get("key")
        if tool == "skip" and not row["params"]:
            actions["skip"] += 1
            continue
        actions[tool + " " + str(key)] += 1
        if (tool, key) not in allowed or row["params"] != {"key": key}:
            bad.append(row["frame"])
            continue
        if i + 1 == len(rows):
            continue  # The clock ends before this input's next observation.
        receipt = rows[i + 1]["previous"]
        held = pictures[i + 1]["held"]["keys"]
        applied = (
            receipt["ok"]
            and receipt["tool"] == tool
            and row["frame"]
            < receipt["run_frame"]
            <= receipt["received_frame"]
            <= rows[i + 1]["frame"]
        )
        expected = (key in held) if tool != "key_up" else (key not in held)
        if not applied or not expected:
            bad.append(row["frame"])
        elif tool not in first:
            first[tool] = {
                "key": key,
                "request": row["frame"],
                "received": receipt["received_frame"],
                "next_picture": rows[i + 1]["frame"],
                "held": held,
            }
    return dict(
        actions=dict(actions),
        first=first,
        invalid=bad,
        demonstrated=not bad and set(first) == {"press_key", "key_down", "key_up"},
    )


def flight(games, case, role, config, hold):
    folder = games / (case + "-" + role)
    result = check(games, case, role, PINS[role], course=config)
    (clock,) = read(folder / "gga_run_details.json")["per_game_results"]
    result["complete"] = (
        result["clean"] and result["drawn"] == 900 and clock_clean(clock)
    )
    result["first_life_gates"] = result["attempts_with_crossings"].get(1, 0)
    result["inputs"] = control_receipts(folder, hold)
    return result


def remapped_flight(previous, table):
    """Describe the same October flight across two documented lift bindings."""

    def intent(row, lift):
        action = row["tool"]
        if action in ("key_down", "key_up") and row["params"] == {"key": lift}:
            return row["frame"], action, "upward thrust"
        return row["frame"], action, row["params"]

    matches = compare_until(previous, table, 896)
    matches["same_flight_intent"] = sum(
        intent(old, "w") == intent(new, "Space")
        for old, new in zip(commands(previous), commands(table), strict=True)
    )
    return matches


def score(games, previous):
    courses = {}
    for case, config in PINS["cases"].items():
        hold = {"B": "Space", "E": "ArrowUp"}[case]
        old, new = (
            flight(games, case, role, config, hold) for role in ("released", "trial")
        )
        assert old["seed"] == new["seed"]
        change = differences(games / (case + "-released"), games / (case + "-trial"))
        assert change is None or change["same_picture"]
        eligible = (
            old["complete"]
            and new["complete"]
            and new["inputs"]["demonstrated"]
            and (new["first_life_gates"] >= max(6, old["first_life_gates"] + 2))
        )
        courses[case] = dict(
            released=old, trial=new, first_change=change, eligible=eligible
        )
    layouts = [c["trial"]["approaches"] for c in courses.values()]
    different_pairs = sum(
        abs(a["upper"] - b["upper"]) > 2 or abs(a["lower"] - b["lower"]) > 2
        for a, b in zip(*layouts)
    )
    prose = read(FLIGHT / "protocol.json")["cases"]["B"]
    repeat = flight(games, "P", "trial", prose, "w")
    reference = check(previous, "B", "trial", PINS["released"], course=prose)
    assert repeat["seed"] == reference["seed"]
    matches = compare_until(previous / "B-trial", games / "P-trial", 896)
    repeat_ok = (
        reference["clean"]
        and repeat["complete"]
        and matches == {"controls": 224, "frames": 896}
    )
    stock = compare_circuits(
        read_circuit(FLIGHT / "gate-approach/qualification/stock", PINS["released"]),
        read_circuit(HERE / "stock", PINS["trial"]),
    )
    clocks = read(HERE / "stock/gga_run_details.json")["per_game_results"]
    stock_ok = (
        all(s["qualifies"] for s in stock.values())
        and len(clocks) == 4
        and all(
            c["elapsed_s"] == 30
            and c["picture_stats"]["drawn"] == 600
            and clock_clean(c)
            for c in clocks
        )
    )
    return dict(
        courses=courses,
        distinct_gate_heights=different_pairs,
        october_across_lift_keys=remapped_flight(
            previous / "B-trial", games / "B-trial"
        ),
        prose_repeat={"matches": matches, "eligible": repeat_ok, "flight": repeat},
        stock=stock,
        stock_eligible=stock_ok,
        eligible=all(c["eligible"] for c in courses.values())
        and repeat_ok
        and stock_ok,
    )
