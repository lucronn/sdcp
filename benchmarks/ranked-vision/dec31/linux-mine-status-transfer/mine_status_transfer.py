"""Fit a detached Fair Mines status reader and check it on recorded organizer episodes."""

import argparse
from base64 import b64decode, b64encode
from collections import Counter, defaultdict
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
import sys
import tarfile

import numpy as np

from judge_schedule import digest, read

HERE = Path(__file__).resolve().parent
WARM = HERE.parent / "kaggle_ranked_vision/mine_restart/warmed"
sys.path.insert(0, str(WARM))
import restart_evidence as images


STATE = HERE.parents[1] / ".state"
JUDGE = STATE / "kaggle-local-judge-20261231"
POLICIES = STATE / "kaggle-camera-policies-20261231"
ORIGINAL = POLICIES / "mine-restart/warmed"
TEACHER = POLICIES / "puzzle-and-tile-readers/warmed"
LINUX = JUDGE / "mine-restart-forecast"
OUTPUT = JUDGE / "mine-status-transfer"
REGIONS = {"loss": images.STATUS["terminal"], "playing": images.STATUS["playing"],
           "win": images.STATUS["terminal"]}
CAP = 80


def save_once(path, value):
    data = (json.dumps(value, indent=2, allow_nan=False) + "\n").encode()
    if path.exists():
        if path.read_bytes() != data:
            raise ValueError(f"Saved evidence differs at {path}")
        return
    with path.open("xb") as writer:
        writer.write(data)


def require(path, expected):
    if digest(path) != expected:
        raise ValueError(f"Source changed at {path}")
    return path


def encoded(mask):
    return b64encode(np.packbits(mask).tobytes()).decode("ascii")


def independent_label(row):
    if not row["metric_valid"]:
        return None
    value = row["value"]
    if type(value) is not int or not 0 <= value <= CAP:
        raise ValueError("Invalid safe-cell count for this registered board")
    if row["state"] == "playing":
        return "playing"
    if row["state"] == "terminal":
        return "win" if value == CAP else "loss"
    return None


class PicturedStatus:
    def __init__(self, model, opening):
        if (model["regions"] != {k: list(v) for k, v in REGIONS.items()}
                or tuple(model["viewport"]) != images.VIEWPORT or set(model["templates"]) != set(REGIONS)):
            raise ValueError("The status model has different classes or camera geometry")
        self.bank = {}
        for label, strings in model["templates"].items():
            masks = [np.unpackbits(np.frombuffer(b64decode(s, validate=True), np.uint8)).reshape(20, 72).astype(bool)
                     for s in strings]
            if not masks or not all(m.any() for m in masks):
                raise ValueError(f"Missing pictured ink for {label}")
            self.bank[label] = np.stack(masks)
        self.min_overlap = model["minimum_overlap"]
        self.margin = model["minimum_margin"]
        self.initial = images.cells(images.pixels(opening))
        self.cache = {}

    def read(self, camera):
        fingerprint = sha256(camera).hexdigest()
        if fingerprint in self.cache:
            return self.cache[fingerprint]
        gray = images.pixels(camera)
        similarities = {}
        for label, bank in self.bank.items():
            observed = images.ink(gray, REGIONS[label])
            intersection = np.logical_and(bank, observed).sum(axis=(1, 2))
            union = np.logical_or(bank, observed).sum(axis=(1, 2))
            similarities[label] = float(np.max(intersection / np.maximum(union, 1)))
        best, second, _ = sorted(similarities, key=similarities.get, reverse=True)
        label = best if (similarities[best] >= self.min_overlap and
                         similarities[best] - similarities[second] >= self.margin) else None
        changed = int((np.abs(images.cells(gray) - self.initial).mean(axis=(2, 3)) > images.CLEAR_MAE).sum())
        # The old receipt verifier's terminal branch is specifically a confirmed loss.
        phase = {"playing": "playing", "loss": "terminal"}.get(label)
        result = dict(label=label, phase=phase, clean=label == "playing" and not changed,
                      changed_cells=changed, template_overlap=similarities)
        self.cache[fingerprint] = result
        return result


def episodes(archive, seeds):
    seen = set()
    with tarfile.open(archive, "r:gz") as pack:
        all_names = pack.getnames()
        if len(set(all_names)) != len(all_names):
            raise ValueError("Archive has duplicate member names")
        names = set(all_names)
        for member in sorted(n for n in names if n.startswith("episodes/") and n.endswith("/case.json")):
            folder = member.rsplit("/", 1)[0]

            def contents(name):
                with pack.extractfile(f"{folder}/{name}") as f:
                    return f.read()

            case = json.loads(contents("case.json"))
            if case["game"] != "fair_mines":
                continue
            key = (case["seed"], case["arm"], case["attempt"])
            if key not in seeds:
                continue
            if key in seen:
                raise ValueError(f"Duplicated episode {key}")
            seen.add(key)
            refs = json.loads(contents("pictures.json"))
            turns = [json.loads(x) for x in contents("turns.jsonl").splitlines()]
            readings = [json.loads(x) for x in contents("readings.jsonl").splitlines()]
            clocks = {int(k): v for k, v in refs.items()}
            restart = None
            if f"{folder}/restart-cameras.json" in names:
                restart = json.loads(contents("restart-cameras.json"))
                clocks = {int(k): v for k, v in restart["camera_digests"].items()}
            for turn in turns:
                if clocks.setdefault(turn["frame"], turn["camera"]) != turn["camera"]:
                    raise ValueError("Issuing JPEG and camera manifest disagree")
            cameras = {}
            for frame, fingerprint in refs.items():
                camera = contents(f"camera-{int(frame):05d}.jpg")
                if sha256(camera).hexdigest() != fingerprint or clocks[int(frame)] != fingerprint:
                    raise ValueError("Retained photograph differs from its frame manifest")
                cameras[fingerprint] = camera
            labels = defaultdict(set)
            for row in readings:
                label = independent_label(row)
                fingerprint = clocks.get(row["frame"])
                if fingerprint in cameras and label is not None:
                    labels[fingerprint].add(label)
            if any(len(v) != 1 for v in labels.values()):
                raise ValueError("Identical pictures have contradictory independent score readings")
            yield case, turns, refs, clocks, cameras, {k: v.pop() for k, v in labels.items()}, restart
    if seen != set(seeds):
        raise ValueError(f"Missing registered episodes: {set(seeds) - seen}")


def selected(audit):
    return sorted((p["seed"], arm, p["attempt"]) for p in audit["pairs"]
                  if p["game"] == "fair_mines" for arm in p["arms"])


def registration():
    dest = OUTPUT / "registration.json"
    history = read(TEACHER / "download/collection.json")
    prior = read(TEACHER / "hosted-audit.json")
    test = read(LINUX / "linux-audit.json")
    train_keys, test_keys = selected(prior), selected(test)
    if (history["status"] != "COMPLETE" or prior["numbered"] != history["numbered"]
            or prior["archive_sha256"] != history["files"]["three-readers-gpu-evidence.tar.gz"]
            or prior["registration"] != history["registration"]
            or {k[0] for k in train_keys} & {k[0] for k in test_keys}):
        raise ValueError("The numbered fitting source or seed separation changed")
    published = read(LINUX / "forecast.json")
    if published["archive"] != test["archive_sha256"] or published["linux_audit"] != digest(LINUX / "linux-audit.json"):
        raise ValueError("Test archive differs from the frozen Linux forecast")
    plan = dict(created_utc=read(dest)["created_utc"] if dest.exists() else datetime.now(timezone.utc).isoformat(),
                teacher=history["numbered"], training_archive=prior["archive_sha256"],
                linux_archive=test["archive_sha256"], training_episodes=train_keys, linux_episodes=test_keys,
                old_calibration=digest(ORIGINAL / "camera-calibration.json"),
                organizer_reader=digest(WARM / "restart_evidence.py"), study=digest(Path(__file__)),
                original_forecast=digest(LINUX / "forecast.json"),
                rule="Fit unique class masks from the older numbered GPU board and the original two Mac templates. "
                     "Use the existing 0.80 overlap and 0.12 class margin. Count unique full JPEGs with independent "
                     "same-frame readings per episode. Test losses, wins and ongoing play on separate Linux seeds. "
                     "The Linux loss that prompted the work is a retrospective diagnostic. Test the fixed model "
                     "again on the numbered warmed restart archive when available.")
    save_once(dest, plan)
    return plan


def fit(plan):
    original = read(require(ORIGINAL / "camera-calibration.json", plan["old_calibration"]))
    bank = {"loss": {original["templates"]["terminal"]}, "playing": {original["templates"]["playing"]}, "win": set()}
    evidence = []
    archive = require(TEACHER / "download/three-readers-gpu-evidence.tar.gz", plan["training_archive"])
    for case, _, _, _, cameras, labels, _ in episodes(archive, plan["training_episodes"]):
        for fingerprint, label in sorted(labels.items()):
            mask = images.ink(images.pixels(cameras[fingerprint]), REGIONS[label])
            if not mask.any():
                raise ValueError("A labeled fitting picture has no ink")
            bank[label].add(encoded(mask))
            evidence.append(dict(seed=case["seed"], arm=case["arm"], jpeg=fingerprint, label=label))
    if set(r["label"] for r in evidence) != set(REGIONS):
        raise ValueError("All three states need original labeled pictures")
    model = dict(registration=digest(OUTPUT / "registration.json"), viewport=list(images.VIEWPORT),
                 regions={k: list(v) for k, v in REGIONS.items()}, minimum_overlap=images.STATUS_MIN,
                 minimum_margin=images.STATUS_MARGIN, templates={k: sorted(v) for k, v in bank.items()},
                 source_examples=evidence)
    save_once(OUTPUT / "model.json", model)
    return model


def grade(archive, keys, model):
    baseline = read(ORIGINAL / "camera-calibration.json")["templates"]
    lanes = []
    for case, turns, refs, clocks, cameras, labels, restart in episodes(archive, keys):
        opening = cameras[turns[0]["camera"]]
        old = images.CameraReader(opening, baseline)
        fitted = PicturedStatus(model, opening)
        votes = []
        for fingerprint, label in sorted(labels.items()):
            photo = cameras[fingerprint]
            before = old.read(photo)["phase"]
            after = fitted.read(photo)
            votes.append(dict(jpeg=fingerprint, label=label, old={"terminal": "loss", "playing": "playing"}.get(before),
                              fitted=after["label"], overlap=after["template_overlap"]))
        clicks = []
        if restart is None:
            raise ValueError("Missing decision and post-input photographs on the target")
        choices = images.nominations(turns, restart["clear_switches"])
        if {str(turns[i]["frame"]): sorted(v) for i, v in choices.items()} != restart["nominated"]:
            raise ValueError("Archived nominations differ from the input receipts")
        for at in sorted(choices):
            def result(reader):
                def frame(n):
                    return reader.read(cameras[clocks[n]])
                return images.click_result(at, turns, refs, frame, restart["camera_digests"])
            clicks.append(dict(old=result(old), fitted=result(fitted)))
        last = turns[-1]
        tail = fitted.read(cameras[last["camera"]])
        end = last["frame"]
        same = sum(clocks.get(i) == last["camera"] for i in range(end - 20, end + 1))
        lanes.append(dict(seed=case["seed"], arm=case["arm"], attempt=case["attempt"], votes=votes, clicks=clicks,
                          final=dict(frame=end, jpeg=last["camera"], label=tail["label"], identical_last_21=same,
                                     overlap=tail["template_overlap"])))
    counts = {}
    for name in ("old", "fitted"):
        counts[name] = {label: dict(Counter(v[name] or "unknown" for lane in lanes for v in lane["votes"]
                                            if v["label"] == label)) for label in REGIONS}
    return dict(archive=digest(archive), fitted_model=digest(OUTPUT / "model.json"), confusion=counts, episodes=lanes)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action", choices=["fit", "linux", "hosted"])
    args = cli.parse_args()
    OUTPUT.mkdir(parents=True, exist_ok=True)
    plan = registration()
    if args.action == "fit":
        result = fit(plan)
        print({k: len(v) for k, v in result["templates"].items()})
        return
    model = read(OUTPUT / "model.json")
    if model != fit(plan):
        raise ValueError("The saved model no longer reproduces from the earlier board")
    if args.action == "linux":
        archive = require(LINUX / "mine-restart-gpu-evidence.tar.gz", plan["linux_archive"])
        keys = plan["linux_episodes"]
    else:
        collected, audit = read(ORIGINAL / "download/collection.json"), read(ORIGINAL / "hosted-audit.json")
        gpu_plan = read(ORIGINAL / "registration.json")
        archive = require(ORIGINAL / "download/mine-restart-gpu-evidence.tar.gz", audit["archive_sha256"])
        if (collected["status"] != "COMPLETE" or collected["numbered"] != audit["numbered"]
                or collected["files"][archive.name] != digest(archive) or audit["registration"] != digest(ORIGINAL / "registration.json")
                or audit["sources"] != read(LINUX / "linux-audit.json")["sources"]
                or {p["seed"] for p in gpu_plan["host"] if p["game"] == "fair_mines"} != {k[0] for k in plan["linux_episodes"]}):
            raise ValueError("Held-out GPU rehearsal differs from the registered player, archive or seeds")
        keys = selected(audit)
    result = grade(archive, keys, model)
    save_once(OUTPUT / f"{args.action}.json", result)
    print(json.dumps(result["confusion"]))


if __name__ == "__main__":
    main()
