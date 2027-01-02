"""Read the photographed Best counter independently and verify the receipt for each fitted slide."""

from argparse import ArgumentParser
from collections import Counter, defaultdict
from hashlib import sha256
from io import BytesIO
import json
import math
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

import numpy as np
from PIL import Image, ImageOps

from study import GAME, KIT, ROOT, STUDY, digest, read, retain
sys.path[:0] = [str(KIT), str(ROOT / "experiments/kaggle_scoring")]
from experiments.kaggle_scoring.owned_policy.audit import delivery, rows
from gga.scoring import floor_of, normalize

OCR = ROOT / ".state/kaggle-owned-opening-transfer-20270101/score-text"
HISTORY = ROOT / ".state/kaggle-camera-policies-20261231/merge-values"
SCORE_SOURCES = ("gga/game.py", "gga/scoring.py", "kaggle_evaluation/gga_gateway.py")


def groups(selection):
    edges = np.diff(np.r_[False, selection, False].astype(np.int8))
    return list(zip(np.flatnonzero(edges == 1), np.flatnonzero(edges == -1), strict=True))


def best_crop(jpeg):
    with Image.open(BytesIO(jpeg)) as source:
        frame = np.asarray(source.convert("RGB"))[:min(215, source.height // 3)].astype(np.int16)
        border = np.max(np.abs(frame - (187, 173, 160)), axis=-1) <= 9
        # The two score boxes share a top edge. The long board border has a different width.
        for y, row in enumerate(border):
            bands = [(l, r) for l, r in groups(row) if 30 <= r - l <= 170 and l >= source.width * .42]
            for (_, first_right), (left, right) in zip(bands, bands[1:]):
                if not 0 < left - first_right < 22:
                    continue
                filled = border[:, left:right].mean(axis=1) >= .32
                for a, b in groups(~filled):
                    if a and b < len(filled) and b - a <= 8:
                        filled[a:b] = True
                for top, bottom in groups(filled):
                    if top <= y < top + 5 and 33 <= bottom - top <= 74:
                        crop = source.crop((int(left), int(top + (bottom - top) * .39), int(right), int(bottom))).convert("L")
                        crop = ImageOps.autocontrast(crop).resize((crop.width * 3, crop.height * 3))
                        return ImageOps.expand(crop, border=12, fill=int(crop.getpixel((2, 2))))
    return None


def pictured(bank):
    frames = defaultdict(list)
    with TemporaryDirectory() as temporary:
        root = Path(temporary)
        crops = []
        for frame, jpeg in bank:
            patch = best_crop(jpeg)
            if patch is not None:
                dest = root / f"{frame}.png"
                patch.save(dest)
                crops.append(dest)
        if crops:
            output = subprocess.check_output([OCR, *crops], text=True, timeout=90)
            for line in output.splitlines():
                result = json.loads(line)
                text = "".join(result["text"]).strip().replace(",", "")
                if re.fullmatch(r"[0-9]{1,7}", text):
                    frames[int(text)].append(int(Path(result["file"]).stem))
    return frames


def calibration():
    transcription = read(HISTORY / "score-transcriptions.json")
    matches = {}
    for name in ("board-a-incumbent", "board-b-fitted", "narrow-b-fitted"):
        raw = (HISTORY / "score-witness" / (name + ".jpg")).read_bytes()
        expected = transcription[name]
        candidates = pictured([(1, raw)])
        if set(candidates) != {expected["best"]} or sha256(raw).hexdigest() != expected["jpeg"]:
            raise ValueError(f"The independent Best-counter reading differs on {name}: {list(candidates)}")
        matches[name] = expected
    return matches


def organizer_score(gateway, scoring):
    """Use the frozen reward and retain periodic readings as earlier evidence."""
    reward = gateway["score"]
    if type(reward) not in (int, float) or not 0 <= reward <= 1:
        raise ValueError("The organizer did not report a valid final normalized reward")
    if scoring["direction"] != "maximize":
        raise ValueError("The photographed Best counter requires a maximum-score reference")
    reference = scoring["reference"]
    floor = floor_of(scoring) or 0
    normalize(floor, reference, "maximize", floor)
    periodic = gateway["render_stats"]["best_by_minute"]
    samples = [value for value in periodic if value is not None]
    if any(type(value) not in (int, float) or not math.isfinite(value) for value in samples) or samples != sorted(samples):
        raise ValueError("The organizer's periodic best readings are invalid or decrease")
    sampled_best = samples[-1] if samples else None
    sampled_reward = normalize(sampled_best, reference, "maximize", floor) if sampled_best is not None else None
    if sampled_reward is not None and sampled_reward > reward + 1e-8:
        raise ValueError("The final organizer reward is below a trusted periodic best")

    if 0 < reward < 1:
        value = floor + reward * (reference - floor)
        if math.isclose(value, round(value), rel_tol=0, abs_tol=1e-8):
            value = round(value)
        low = high = value
    elif reward == 0:
        low, high = sampled_best, floor
    else:
        low, high = max(reference, sampled_best) if sampled_best is not None else reference, None
    return dict(final_normalized=reward, final_raw=low if low == high else None, final_raw_bounds=[low, high],
                periodic_by_minute=periodic, periodic_best=sampled_best, periodic_normalized=sampled_reward,
                final_advanced=sampled_reward is not None and reward > sampled_reward + 1e-8,
                reference=reference, floor=floor)


def arm(study, label, kind, plan):
    path = study / "capture" / label / kind
    receipt = read(path / "receipt.json")
    player = plan["players"][kind]
    trial = plan["cases"][label]
    if (receipt["notebook"] != player["notebook_sha256"] or receipt["registration"] != digest(study / "registration.json")
            or any(digest(path / name) != sha for name, sha in receipt["files"].items())
            or any(digest(path / "participant" / name) != sha for name, sha in player["installed"].items())):
        raise ValueError("The received notebook, weights, cameras or input ledger changed")
    gateway = read(path / "gateway.json")
    turns = rows(path / "turns.jsonl")
    clock = delivery(turns, plan["game_seconds"], gateway)
    if (gateway["seed"] != trial["seed"] or gateway["game_id"] != GAME or not clock["clean"] or not clock["complete"]
            or digest(path / "opening.jpg") != turns[0]["jpeg_sha256"]):
        raise ValueError("The completed practice game or input clock differs from the registered board")
    organizer = organizer_score(gateway, trial["spec"]["scoring"])
    low, high = organizer["final_raw_bounds"]
    decisions = Counter()
    with ZipFile(path / "cameras.zip") as archive:
        expected_frames = [f"{turn['frame']:05d}.jpg" for turn in turns]
        if archive.namelist() != expected_frames:
            raise ValueError("The camera archive differs from the decision grid")
        sample = []
        for i, (name, turn) in enumerate(zip(expected_frames, turns, strict=True)):
            jpg = archive.read(name)
            if sha256(jpg).hexdigest() != turn["jpeg_sha256"]:
                raise ValueError("A captured frame differs from its recorded digest")
            if i % 4 == 0 or i >= len(turns) - 6:
                sample.append((turn["frame"], jpg))
            role = (turn["reply"].get("meta") or {}).get("number_merge")
            if role:
                decisions[role] += 1
        readings = pictured(sample)
        repeated = {value: times for value, times in readings.items() if len(times) >= 2}
        above = {value: times for value, times in repeated.items() if high is not None and value > high}
        peak = max((value for value in repeated if value not in above), default=None)
        witness = None
        if peak is not None:
            selected = repeated[peak][-2:]
            jpeg = archive.read(f"{selected[-1]:05d}.jpg")
            target = path / "best-score.jpg"
            if target.exists() and target.read_bytes() != jpeg:
                target = path / f"best-score-{selected[-1]:05d}.jpg"
            if target.exists():
                if target.read_bytes() != jpeg:
                    raise ValueError("The saved Best-counter witness changed")
            else:
                target.write_bytes(jpeg)
            witness = dict(value=peak, frames=selected, jpeg=sha256(jpeg).hexdigest())
    picture_evidence = dict(above_final=[dict(value=value, frames=above[value]) for value in sorted(above)],
                            final_minus_photo=(organizer["final_raw"] - peak
                                               if organizer["final_raw"] is not None and peak is not None else None))
    return dict(notebook=receipt["notebook"], receipt=digest(path / "receipt.json"), raw=low,
                normalized=organizer["final_normalized"], organizer=organizer, picture_evidence=picture_evidence,
                role_counts=dict(decisions), photographed=witness, clock=clock,
                opening=turns[0]["jpeg_sha256"], browser=gateway["render_stats"]["browser"],
                renderer=gateway["render_stats"]["gl_renderer"])


def audit(study, output=None):
    calibration_cases = calibration()
    plan = read(study / "registration.json")
    scorer = {name: digest(KIT / name) for name in SCORE_SOURCES}
    if any(plan["sdk"][name] != identity for name, identity in scorer.items()):
        raise ValueError("The released organizer scoring source differs from the enrollment")
    games = {}
    for label, case in plan["cases"].items():
        before, after = (arm(study, label, k, plan) for k in ("incumbent", "candidate"))
        if any(before[k] != after[k] for k in ("opening", "browser", "renderer")):
            raise ValueError("The two notebooks were given different opening or renderer conditions")
        baseline_ceiling = before["organizer"]["final_raw_bounds"][1]
        passed = bool(before["photographed"] and after["photographed"] and baseline_ceiling is not None
                      and before["raw"] is not None
                      and after["raw"] is not None and after["raw"] > baseline_ceiling
                      and after["photographed"]["value"] > baseline_ceiling
                      and after["role_counts"].get("fitted-slide", 0) > 0)
        games[label] = dict(seed=case["seed"], incumbent=before, candidate=after, passed=passed)
    result = dict(registration=digest(study / "registration.json"), calibration=calibration_cases,
                  counter_sha256=digest(OCR), scorer=scorer, fit=plan["fit"], trials=games,
                  promotion=all(row["passed"] for row in games.values()))
    retain(output or study / "comparison.json", result)
    print({key: [v["incumbent"]["raw"], v["candidate"]["raw"], v["candidate"]["photographed"]]
           for key, v in games.items()}, result["promotion"], flush=True)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("--study", type=Path, default=STUDY)
    cli.add_argument("--output", type=Path, help="Write a separate regrade alongside a retained comparison")
    cli.add_argument("--calibrate", action="store_true")
    args = cli.parse_args()
    if args.calibrate:
        print(calibration(), flush=True)
    else:
        audit(args.study.resolve(), args.output)
