"""Fit the full-frame pointer ranker with confirmed camera and action traces."""

from argparse import ArgumentParser
from collections import Counter
import fcntl
import json
from pathlib import Path
import sys
from zipfile import ZipFile

import numpy as np
import torch


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
POINTER = HERE.parent / "pointer_review"
sys.path[:0] = [str(ROOT), str(POINTER)]
from experiments.kaggle_ranked_vision.owned_policy.pointer_review import fit as original
from portable import Brief, candidates, instruction, picture


STATE = ROOT / ".state"
OWNED = STATE / "kaggle-owned-policy-20270101"
OUT = STATE / "kaggle-owned-moving-target-transfer-20270102"
SIGNAL = OWNED / "pointer-review/live"
CLEAR = STATE / "kaggle-clear-shots-20261228"
WEIGHTS = OUT / "pointer-review.npz"
RECEIPT = OUT / "fit.json"
PLAN = OUT / "training-plan.json"
BASE = OWNED / "pointer-review/pointer-review.npz"
HELD_OUT = ("moth_watch",)
REPEAT = 3
digest, read, seal = original.digest, original.read, original.seal


def pin(path, identity):
    if digest(path) != identity:
        raise ValueError(f"The registered camera or receipt changed at {path}")
    return path


def rows(path):
    return {row["frame"]: row for row in (json.loads(line) for line in path.read_bytes().splitlines())}


def confirmed(receipt, frame):
    return (receipt.get("ok") is True and receipt.get("tool") == "click" and receipt.get("frame") == frame
            and not any(receipt.get(key) for key in ("error", "dropped", "notice", "replaced")))


def observed_candidates(now, old, scope, pointer, target, center=None):
    _, _, viewport = picture(now)
    ranked = candidates(now, old, 4, 4, scope, pointer)
    if not ranked:
        return None
    center = center if center is not None else target
    nearby = [(np.linalg.norm(np.subtract(np.multiply(item.center, viewport), center)), item)
              for item in ranked if not item.friend_overlap]
    if not nearby:
        return None
    distance, best = min(nearby, key=lambda pair: pair[0])
    if (distance > min(viewport) * .045 or np.linalg.norm(np.subtract(best.xy, target)) > min(viewport) * .065
            or scope.moving and not bool(best.descriptor[13])):
        return None
    distractors = [item for item in ranked if item.friend_overlap]
    # Other unfired playable targets have unknown outcomes, so they stay out of the labels.
    return None, [best, *distractors], np.asarray([True, *[False] * len(distractors)], dtype=bool)


def clear_shots():
    report = read(CLEAR / "comparison.json")
    if not report["passed"]:
        raise ValueError("The Clear Shots donor did not pass its camera comparison")
    samples, witnesses, rejected = [], [], Counter()
    for skin in ("word", "icon"):
        summary = report["games"][skin]["trial"]
        folder = CLEAR / "pairs" / (skin + "-trial") / "game"
        if not summary["verified"]:
            raise ValueError("Clear Shots did not verify the illustrated hit cue")
        turns = rows(pin(folder / "turns.jsonl", summary["evidence"]["turns.jsonl"]))
        for shot in summary["shots"]:
            if not shot["verified"] or shot["result"] != "H":
                continue
            frame = shot["request"]
            row, prior, following = (turns.get(n) for n in (frame, frame-4, frame+4))
            if (not all((row, prior, following)) or following["image_sha256"] != shot["picture"]
                    or row["tool"] != "click" or [row["params"][key] for key in ("x", "y")] != shot["point"]
                    or not confirmed(following["previous"], frame+4)):
                rejected["incomplete_delivery"] += 1
                continue
            fingerprints = [turn["image_sha256"] for turn in (row, prior, following)]
            now, old, _ = (pin(folder / "pictures" / f"{identity}.jpg", identity).read_bytes() for identity in fingerprints)
            row_sample = observed_candidates(now, old, Brief("red", ("green",), False, True), None,
                                             shot["point"], shot["last_center"])
            if row_sample is None:
                rejected["no_matched_track"] += 1
                continue
            samples.append(row_sample)
            witnesses.append(dict(game="clear_shots", arm=skin, frame=frame, point=shot["point"],
                                  cameras=fingerprints, receipt=following["previous"], notebook=summary["notebook"]))
    return samples, witnesses, dict(rejected)


def signal_lanterns():
    report = read(SIGNAL / "signal-focused-grade.json")
    folder = SIGNAL / "capture/focused/signal_lanterns"
    receipt = read(folder / "receipt.json")
    source_plan = read(pin(SIGNAL / "registration.json", receipt["registration"]))
    spec = source_plan["games"]["signal_lanterns"]["spec"]
    scope = instruction(spec["description"], spec["controls"])
    turns = rows(pin(folder / "turns.jsonl", receipt["files"]["turns.jsonl"]))
    archive = pin(folder / "cameras.zip", receipt["files"]["cameras.zip"])
    samples, witnesses, rejected = [], [], Counter()
    with ZipFile(archive) as photos:
        def original_camera(frame):
            photo = photos.read(f"{frame:05d}.jpg")
            if original.sha256(photo).hexdigest() != turns[frame]["jpeg_sha256"]:
                raise ValueError("The original Signal Lanterns camera changed")
            return photo

        for correction in report["corrections"]:
            if not (gain := correction.get("pictured_gain")):
                continue
            frame = correction["issued"]
            row, after, score = (turns.get(n) for n in (frame, frame+4, gain["frame"]))
            if (not all((row, after, score)) or score["jpeg_sha256"] != gain["jpeg"]
                    or correction["applied"] != frame+4 or row["reply"]["tool"] != "click"
                    or row["reply"]["params"] != row["delivered"]["params"] or not confirmed(after["previous"], frame+4)
                    or not confirmed(row["delivered"]["receipt"], frame+4)):
                rejected["incomplete_delivery"] += 1
                continue
            watched = (frame, *(n for n in (frame-4,) if n in turns), frame+4, gain["frame"])
            images = {index: original_camera(index) for index in watched}
            point = [row["reply"]["params"][key] for key in ("x", "y")]
            sample = observed_candidates(images[frame], images.get(frame-4), scope, row["held"].get("pointer"), point)
            if sample is None:
                rejected["no_matched_target"] += 1
                continue
            samples.append(sample)
            witnesses.append(dict(game="signal_lanterns", frame=frame, point=point, score=gain["score"],
                                  cameras=[turns[n]["jpeg_sha256"] for n in watched], receipt=after["previous"]))
    return samples, witnesses, dict(rejected)


def fit():
    paths = (Path(__file__), POINTER / "fit.py", POINTER / "portable.py", CLEAR / "comparison.json",
             SIGNAL / "signal-focused-grade.json", SIGNAL / "capture/focused/signal_lanterns/receipt.json", BASE)
    plan = dict(synthetic=original.FOLDS, recorded_titles=["clear_shots", "signal_lanterns"],
                live_holdout=list(HELD_OUT), real_sample_weight=REPEAT,
                nominal_effect_frames=4, sources={str(path): digest(path) for path in paths},
                method="Train the existing full-frame candidate ranker from scratch. Require a consecutive successful "
                       "click receipt and a separately pictured hit for real labels. Preserve the separate synthetic "
                       "development and blind scene families. Use exactly the same visual feature extractor in both arms.")
    if PLAN.exists():
        if read(PLAN) != json.loads(json.dumps(plan)):
            raise ValueError("The registered training sources have changed")
    else:
        seal(PLAN, plan)
    if RECEIPT.exists():
        report = read(RECEIPT)
        pin(WEIGHTS, report["weights_sha256"])
        if report["registration_sha256"] != digest(PLAN):
            raise ValueError("The fitted export uses different training data")
        return report
    clear, shot_witnesses, clear_dropped = clear_shots()
    signal, signal_witnesses, signal_dropped = signal_lanterns()
    if min(len(clear), len(signal)) < 5:
        raise ValueError(f"Insufficient independently confirmed real targets ({len(clear)}, {len(signal)})")
    examples = OUT / "recorded-labels.json"
    seal(examples, dict(registration=digest(PLAN), labels=shot_witnesses + signal_witnesses,
                        dropped={"clear_shots": clear_dropped, "signal_lanterns": signal_dropped}))
    torch.set_num_threads(2)
    source = original.extract("train")
    model, measurements = original.learn(source + REPEAT * (clear + signal), False)
    dev = original.extract("development")
    candidate, gate, _ = original.calibrate(dev, model, "ranker")
    blind = original.extract("blind")
    with np.load(BASE, allow_pickle=False) as raw:
        before = {name: raw[name] for name in raw.files}
    old_stats, new_stats = (original.observations(blind, policy, "ranker")[0] for policy in (before, candidate))
    if gate is None:
        raise ValueError("The live candidate has no calibrated developer-only precision gate")
    staging = WEIGHTS.with_suffix(".pending")
    with staging.open("wb") as stream:
        np.savez_compressed(stream, **candidate)
    staging.replace(WEIGHTS)
    report = dict(registration_sha256=digest(PLAN), camera_labels_sha256=digest(examples),
                  weights_sha256=digest(WEIGHTS), original_weights_sha256=digest(BASE), predictor_sha256=digest(POINTER / "portable.py"),
                  training=measurements, real_accepted={"clear_shots": len(clear), "signal_lanterns": len(signal)},
                  gate=gate, blind=dict(exact_parent=old_stats, candidate=new_stats))
    seal(RECEIPT, report)
    print(json.dumps(report), flush=True)
    return report


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("command", choices=("fit",))
    cli.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    with (OUT / "fit.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        fit()
