"""Compare original accepted controls and camera trajectories for a registered race pair."""

from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
from itertools import zip_longest
from pathlib import Path
import json
import subprocess
import sys

from run import HERE, ROLES, read, save
from compare import ledgers


def compare_observations(left, right, through):
    """Describe original observation differences up to and including the steering request."""
    fields = Counter()
    compared = 0
    first_different = None
    first_game_difference = None
    absent = object()
    with left.open() as a, right.open() as b:
        for x, y in zip_longest(a, b):
            previous = json.loads(x) if x else {}
            trial = json.loads(y) if y else {}
            frame = min(row["frame"] for row in (previous, trial) if row)
            if through is not None and frame > through:
                break
            compared += 1
            differences = set()
            for key in (previous.keys() | trial.keys()) - {"request_sha256"}:
                v, w = previous.get(key, absent), trial.get(key, absent)
                if v == w:
                    continue
                if key == "last_action" and isinstance(v, dict) and isinstance(w, dict):
                    differences.update(
                        "last_action." + k
                        for k in v.keys() | w.keys()
                        if v.get(k, absent) != w.get(k, absent)
                    )
                else:
                    differences.add(key)
            fields.update(differences)
            if first_different is None and differences:
                first_different = frame
            if first_game_difference is None and differences - {"last_action.wall_latency_s"}:
                first_game_difference = frame
    return dict(
        requests_compared=compared,
        differing_fields=dict(sorted(fields.items())),
        first_different_packet=first_different,
        first_difference_other_than_relay_time=first_game_difference,
    )


def compare_pair(root, case, scores, forecast):
    seed, seconds, _ = read(HERE / "courses.json")[case]
    roles = {}
    recordings = {}
    for role in ROLES:
        game = root / (case + "-" + role)
        frames, actions, keys = ledgers(game)
        recordings[role] = (frames, actions, keys)
        data = scores[role]
        rec = read(game / "practice.json")
        peak = rec["practice_score"]["picture"]
        assert data["role"] == role and data["case"] == case and data["course"] == (seed or "stock")
        assert data["notebook"] == read(HERE / "builds.json")[role]["notebook"]
        assert data["best"] == rec["practice_score"]["value"] == peak["score"]
        assert (
            frames[peak["frame"]] == peak["sha256"] == sha256((game / peak["image"]).read_bytes()).hexdigest()
        )
        assert frames[data["final_frame"]] == data["final_picture"]
        opening = rec["racing_opening"]
        for sample in (opening["menu"], opening["start"], *opening["samples"]):
            assert frames[sample["frame"]] == sample["image_sha256"]
        roles[role] = {
            k: data[k]
            for k in (
                "notebook",
                "seconds",
                "best",
                "final",
                "last_confirmed_score",
                "last_confirmed_frame",
                "turns",
                "reproduced",
                "complete",
                "received",
                "pictures",
                "drawn",
                "colors",
                "crashes",
                "final_picture",
                "final_frame",
                "raw",
                "saved",
            )
        }
        roles[role].update(
            peak=peak, layout=opening["layout_sha256"], practice_layout=rec.get("practice_racing_layout")
        )

    def first(index):
        left, right = (recordings[r][index] for r in ROLES)
        return next((k for k in sorted(left.keys() | right.keys()) if left.get(k) != right.get(k)), None)

    different_picture, requested, accepted = (first(i) for i in range(3))
    prefix = compare_observations(
        *(root / (case + "-" + role) / "packets.jsonl" for role in ROLES), through=requested
    )
    counterfactual = next(iter(forecast["steering"]), None)
    expected = counterfactual["frame"] if counterfactual else None
    contrast = {}
    if requested is not None:
        for role in ROLES:
            frames, actions, keys = recordings[role]
            contrast[role] = dict(
                picture=frames.get(requested),
                reply=actions.get(requested),
                next_keys=[keys.get(t) for t in range(requested + 4, requested + 8)],
            )
    checks = dict(
        complete=all(v["complete"] for v in roles.values()),
        all_replies=all(
            v["reproduced"] == v["turns"] and v["received"] == v["turns"] - 1 for v in roles.values()
        ),
        same_layout=roles["release"]["layout"] == roles["trial"]["layout"],
        same_until_changed_reply=requested == expected
        and (different_picture is None or (requested is not None and different_picture > requested + 3))
        and (accepted is None or (requested is not None and accepted >= requested + 4)),
        no_extra_crash=len(roles["trial"]["crashes"]) <= len(roles["release"]["crashes"]),
        no_score_loss=roles["trial"]["best"] >= roles["release"]["best"],
    )
    if requested is not None and expected == requested:
        checks["same_until_changed_reply"] &= all(
            contrast[r]["reply"] == counterfactual[r] and contrast[r]["picture"] == counterfactual["picture"]
            for r in ROLES
        )
    return dict(
        case=case,
        course=seed or "stock",
        seconds=seconds,
        first_different_request=requested,
        first_different_accepted_key=accepted,
        first_different_picture=different_picture,
        observation_prefix=prefix,
        contrast=contrast,
        roles=roles,
        checks=checks,
        forecast=forecast,
    )


def evaluate(root, case):
    evidence = root / "evidence"
    for role in ROLES:
        subprocess.run([sys.executable, HERE / "run.py", root, case, "--score", role], check=True)
        subprocess.run(
            [
                sys.executable,
                HERE / "forecast.py",
                root,
                case,
                role,
                evidence / (role + "-forecast-trace.json"),
            ],
            check=True,
        )
    forecast = evidence / "forecast.json"
    subprocess.run([sys.executable, HERE / "forecast.py", root, case, "grade", forecast], check=True)
    report = compare_pair(root, case, {r: read(evidence / (r + ".json")) for r in ROLES}, read(forecast))
    cause = evidence / "restored-rate.json"
    subprocess.run([sys.executable, HERE / "intervene.py", root, case, forecast, cause], check=True)
    report["restored_rate"] = read(cause)
    return report


def qualify(native):
    fresh = ["fresh-" + s for s in "abcd"]
    trials = ["stock", *fresh]
    assert set(native) == {"development", *trials}
    targets = sum(native[c]["forecast"]["changed"]["tracks"] for c in fresh)
    sums = {r: sum(native[c]["forecast"]["changed"]["absolute_error_sum"][r] for c in fresh) for r in ROLES}
    comparison = [
        c
        for c in fresh
        if native[c]["forecast"]["changed"]["tracks"]
        and native[c]["forecast"]["changed"]["mean_absolute_error"]["trial"]
        <= native[c]["forecast"]["changed"]["mean_absolute_error"]["release"]
    ]
    improved = [
        c for c in trials if native[c]["roles"]["trial"]["best"] > native[c]["roles"]["release"]["best"]
    ]
    checks = {k: all(native[c]["checks"][k] for c in trials) for k in native["stock"]["checks"]}
    checks.update(
        distinct_layouts=len({native[c]["roles"]["release"]["layout"] for c in native}) == len(native),
        enough_measured_targets=targets >= 20,
        lower_forecast_error=sums["release"] > 0 and sums["trial"] <= 0.75 * sums["release"],
        consistent_fresh_forecasts=len(comparison) >= 3,
        score_gain=len(improved) >= 2,
    )
    return dict(
        checks=checks,
        eligible_for_starter_checks=all(checks.values()),
        improved=improved,
        unchanged_or_better_forecast=comparison,
        changed_tracks=targets,
        fresh_absolute_error_sum=sums,
        fresh_mean={r: sums[r] / targets if targets else None for r in ROLES},
    )


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("root", type=lambda p: Path(p).resolve())
    cli.add_argument("case", choices=read(HERE / "courses.json"))
    cli.add_argument("output", type=Path)
    a = cli.parse_args()
    data = evaluate(a.root, a.case)
    save(a.output, data)
    print(a.case, data["checks"], data["first_different_request"])
