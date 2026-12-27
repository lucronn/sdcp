"""Check the seam rule on the six fixed cameras used by the health reader study."""
from argparse import ArgumentParser
from collections import Counter
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import sys
from unittest.mock import patch
from zipfile import Path as CameraPath

import outline_audit as outline
from seam import outlined_player

HERE = Path(__file__).resolve().parent


def describe(player):
    if player is None:
        return None
    return dict(center=list(player[:2]), filled=round(143 * player[2]))


def distance(player, label):
    """Squared Euclidean distance in board coordinates."""
    return (player[0] - label[0]) ** 2 + (player[1] - label[1]) ** 2


def check_reading(counts, jpeg, before, after):
    counts["detector_calls"] += 1
    if before is None:
        assert after is None
        counts["missing"] += 1
        return {}
    counts["detected"] += 1
    # outlined_player returns the incoming tuple itself on every rejection.
    counts["abstained" if after is before else "accepted"] += 1
    label = outline.native_center(jpeg, before[:2])
    counts["labeled" if label else "unlabeled"] += 1
    result = dict(trial=describe(before), diagnostic=describe(after), native_center=label)
    if before == after:
        return result

    counts["changed_readings"] += 1
    counts["position_changes"] += before[:2] != after[:2]
    counts["horizontal_changes"] += before[0] != after[0]
    counts["vertical_changes"] += before[1] != after[1]
    counts["health_changes"] += before[2] != after[2]
    if label is None:
        verdict = "unsupported"
    else:
        old, new = distance(before, label), distance(after, label)
        result["squared_distance"] = [old, new]
        if new < old:
            verdict = "improved"
        elif new > old:
            verdict = "worsened"
        else:
            verdict = "tied"
        counts["corrected_to_exact"] += new == 0 and old > 0
        counts["lost_exact"] += old == 0 and new > 0
        counts["strict_width_labels"] += label[2]
    counts[verdict] += 1
    return dict(result, verdict=verdict)


def compare(folder, selected, trial, selected_hash, reference, crash):
    counts = Counter(requests=0, detector_calls=0, missing=0, detected=0, accepted=0,
                     abstained=0, labeled=0, unlabeled=0, changed_readings=0,
                     position_changes=0, horizontal_changes=0, vertical_changes=0,
                     health_changes=0, improved=0, worsened=0, tied=0, unsupported=0,
                     corrected_to_exact=0, lost_exact=0, strict_width_labels=0,
                     changed_commands=0, isolated_changes=0)
    examples = {}
    requests = {row["frame"]: row["wire_sha256"] for row in
                map(json.loads, (folder / "camera-requests.jsonl").read_bytes().splitlines())}
    step = trial.Agent.step
    locate = trial.track_player
    project = trial.race_colors
    shadow = trial.Agent()

    def turn(driver, obs, tools, *, apply):
        masks = None
        pair = None

        def capture(image):
            nonlocal masks
            masks = project(image)
            return masks

        def measure(ink, filled, near=None):
            nonlocal pair
            assert pair is None and ink is masks.car and filled is masks.filled
            observed = locate(ink, filled, near)
            corrected = outlined_player(masks, observed)
            pair = (observed, corrected)
            return corrected if apply else observed

        with patch.object(trial, "race_colors", capture), patch.object(trial, "track_player", measure):
            return step(driver, obs, tools), pair

    def compare_step(driver, obs, tools):
        # The old audit still receives the actual trial reply on every input.
        # The shadow keeps its own memory, but gets the same recorded requests.
        prefix = deepcopy(driver)
        baseline, pair = turn(driver, obs, tools, apply=False)
        diagnostic, _ = turn(shadow, obs, tools, apply=True)
        counts["requests"] += 1
        row = check_reading(counts, obs.image, *pair) if pair else {}
        changed = "verdict" in row
        isolated = baseline
        if changed:
            # Separate a direct effect on this reply from effects of earlier changes.
            isolated, repeated = turn(prefix, obs, tools, apply=True)
            assert repeated == pair
        original = [baseline.tool, baseline.params]
        revised = [diagnostic.tool, diagnostic.params]
        direct = [isolated.tool, isolated.params]
        counts["changed_commands"] += original != revised
        counts["isolated_changes"] += original != direct
        target = crash and obs.frame == 132
        if changed or original != revised or target:
            event = dict(frame=obs.frame, image=sha256(obs.image).hexdigest(),
                         request=requests[obs.frame], **row, trial_command=original,
                         diagnostic_command=revised, isolated_command=direct)
            if target:
                examples["frame_132"] = event
            if changed:
                examples.setdefault("first_" + row["verdict"], event)
                examples.setdefault("first_changed_reading", event)
            if original != revised:
                examples.setdefault("first_changed_command", event)
        return baseline

    with patch.object(trial.Agent, "step", compare_step):
        prior = outline.replay(folder, selected, trial, selected_hash)
    # Compare every published count, first event, image and command after
    # normalizing tuples and numeric JSON object keys in the in-memory report.
    assert json.loads(json.dumps(prior)) == {k: v for k, v in reference.items() if k != "archive"}
    assert counts["requests"] == 2999 == len(requests)
    assert counts["detected"] == counts["abstained"] + counts["accepted"]
    assert counts["detected"] == counts["labeled"] + counts["unlabeled"]
    assert counts["changed_readings"] == sum(counts[k] for k in ("improved", "worsened", "tied", "unsupported"))
    if crash:
        assert "frame_132" in examples
    return dict(counts=counts, **examples)


def audit(selected_path, trial_path, kit):
    sys.path[:0] = [str(selected_path), str(kit)]
    import agent

    source = HERE / "outline-results.json"
    reference = outline.read(source)
    pins = outline.read(outline.BASE / "package.json")
    candidate = outline.read(HERE / "package.json")
    assert reference["selected"] == pins["notebook"] and reference["trial"] == candidate["notebook"]
    assert sha256(Path(agent.__file__).read_bytes()).hexdigest() == pins["agent"]
    assert sha256((trial_path / "agent.py").read_bytes()).hexdigest() == candidate["agent"]
    trial = outline.load_policy("trial_before_seam", trial_path)
    cases = {}
    total = Counter()
    for name, old in reference["cases"].items():
        results = outline.ORIGINAL if name == "crash" else outline.PREVIOUS / "results"
        metadata = outline.read(results / name / "off_line-archive.json")
        assert metadata["sha256"] == old["archive"]
        with outline.paired_cameras(metadata) as archive:
            folder = CameraPath(archive, at="selected/off_line/")
            report = compare(folder, agent, trial, pins["notebook"], old, name == "crash")
        total.update(report["counts"])
        cases[name] = report
        print(name, dict(report["counts"]), file=sys.stderr, flush=True)
    assert total["requests"] == reference["total"]["requests"] == 17994
    return dict(selected=pins["notebook"], trial=candidate["notebook"],
                outline_sha256=sha256(source.read_bytes()).hexdigest(),
                seam_sha256=sha256((HERE / "seam.py").read_bytes()).hexdigest(),
                outline_report_reproduced=True, total=total, cases=cases)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    for arg in ("selected", "trial", "kit"):
        parser.add_argument(arg, type=Path)
    args = parser.parse_args()
    report = audit(args.selected.resolve(), args.trial.resolve(), args.kit.resolve())
    print(json.dumps(report, indent=2))
