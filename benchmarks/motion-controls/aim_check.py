"""Regrade the paired single- and two-hazard aiming reports against the #389 draws."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from math import dist
from pathlib import Path
from runpy import run_path
import sys


PARENT_BUILD = "e0ca09557c9f9151e8c2ca8af3a679f962fa1a429645a353982195d09cba7686"
COMPATIBILITY = "ffc0550bbf21fbeaf28bdc3447f4b695ef41d97ddf9850ff2f519251ca8f0fbe"
REGISTRATION = "46005126152db83b99b7a8965da91dd92ca8e50ae3c45c6fc7110f1dbbf164a7"
PACKETS = ("open", "blocked", "withheld")
# Canonical inputs from both the parent and separate runs in first-moves/compatibility.json.
INPUTS = {
    "shots": "5984e0d7d2fb1eff18a05800150734022f55bda45bcb34bc8ddbae879c9e9adb",
    "targets": "0681edc12daafb9c3613d3c6320fffcf91d786787e16e64e611c859ad8c3acd0",
}


def read(path, pin=None):
    payload = path.read_bytes()
    if pin and sha256(payload).hexdigest() != pin:
        raise ValueError(f"Changed reference: {path.name}")
    return json.loads(payload)


def input_digest(rows):
    """Include the ordered geometry, instructions, control variants and all frame hashes."""
    digest = sha256()
    for row in rows:
        scene = {k: v for k, v in row.items() if k not in PACKETS}
        for key in PACKETS:
            scene[key] = row[key]["images"]
        digest.update(json.dumps(scene, sort_keys=True, separators=(",", ":")).encode())
    return digest.hexdigest()


def verify_shot(row, key, reply):
    """The single-hazard judge stores its geometric tests before summarizing."""
    if reply["tool"] != "click":
        assert not any(k in reply for k in ("forbidden", "crossed", "effect_hit", "hit"))
        return
    params = reply["params"]
    point = params["x"], params["y"]
    forbidden = dist(point, row["hazard"][-1]) <= row["large"]
    crossed = any(dist(point, q) <= row["large"] for q in row["hazard"][3:])
    on_target = (dist(point, row["primary"][-1]) <= row["large"] or
                 dist(point, row["clear"][-1]) <= row["small"])
    effect = (key == "open" and params.get("button", "left") == "left" and
              reply["ns"] < 200_000_000 and on_target and not forbidden)
    assert reply["forbidden"] == forbidden and reply["crossed"] == crossed
    assert reply["effect_hit"] == effect and reply["hit"] == (effect and not crossed)


def regrade(path, notebook, name, expected, summarize):
    data = read(path)
    assert data["notebook"] == notebook
    for field, value in expected.items():
        assert data[field] == value, (path.name, field)
    rows = data["windows"]
    assert input_digest(rows) == INPUTS[name], path.name
    actions = []
    for row in rows:
        for key in PACKETS:
            reply = row[key]
            assert type(reply["ns"]) is int and reply["ns"] > 0
            if name == "shots":
                verify_shot(row, key, reply)
            actions.append((reply["tool"], reply["params"]))
    summary = summarize(rows)
    assert data["summary"] == summary, path.name
    return summary, actions


def compare(benchmarks, parent, trial, logs):
    base = benchmarks / "first-moves"
    pins = read(base / "compatibility.json", COMPATIBILITY)
    sdk = read(base / "unseen/registration.json", REGISTRATION)["sdk"]
    books = {"parent": parent, "trial": trial}
    result = dict(books)
    for name, folder, threshold in (("shots", "clear-shots", 168), ("targets", "hazard-colors", 990)):
        pin = pins[name]
        referee = benchmarks / folder / "trials.py"
        assert sha256(referee.read_bytes()).hexdigest() == pin["referee"]
        judge = run_path(str(referee))
        if name == "shots":
            dependencies = judge["SOURCES"]
            for path, digest in dependencies.items():
                assert sha256((benchmarks / path).read_bytes()).hexdigest() == digest
            kit = sdk["gga/protocol.py"]
        else:
            dependencies, *_ = judge["sources"](benchmarks)
            kit = {p: sdk["gga/" + p] for p in ("protocol.py", "inputs.py", "lockstep.py")}
        expected = dict(seed=pin["seed"], referee=pin["referee"], dependencies=dependencies,
                        sdk=kit, fps=20, delay=4, python=sys.version.split()[0],
                        pillow=judge["pillow_version"])
        report = dict(expected, inputs=INPUTS[name], reports={})
        actions = {}
        for role, notebook in books.items():
            path = logs / f"{role}-{name}.json"
            report[role], actions[role] = regrade(path, notebook, name, expected, judge["summarize"])
            report["reports"][role] = sha256(path.read_bytes()).hexdigest()
        pairs = zip(actions["parent"], actions["trial"], strict=True)
        report["changed_actions"] = sum(before != after for before, after in pairs)
        before = report["parent"]["latency_ms"]["50"]
        after = report["trial"]["latency_ms"]["50"]
        report["speedup"] = before / after
        checks = {"hits": report["trial"]["hits"] >= threshold}
        for role in books:
            summary = report[role]
            checks[role] = summary["passed"] and not any(summary[k] for k in (
                "late", "unexpected", "forbidden_hits", "occupied_during_delay", "failed_controls"))
        if name == "targets":
            checks["below_22_5_ms"] = after < 22.5
            checks["below_half_parent"] = after * 2 < before
        result[name] = dict(report, checks=checks, passed=all(checks.values()))
    result["passed"] = all(result[name]["passed"] for name in INPUTS)
    return result


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for field in ("benchmarks", "parent_build", "trial_build", "logs", "output"):
        cli.add_argument(field, type=lambda value: Path(value).resolve())
    args = cli.parse_args()
    if not __debug__ or not sys.flags.isolated:
        cli.error("Use python -I -B with assertions enabled")
    parent = read(args.parent_build, PARENT_BUILD)["notebook"]
    trial = read(args.trial_build)
    assert trial["parent"] == parent and trial["notebook"] != parent
    result = compare(args.benchmarks, parent, trial["notebook"], args.logs)
    with args.output.open("x") as out:
        print(json.dumps(result, indent=2, allow_nan=False), file=out)
    for name in INPUTS:
        row = result[name]
        print(name, row["trial"]["hits"], "hits,", row["changed_actions"], "changed actions,",
              round(row["speedup"], 2), "times faster,", row["checks"])
