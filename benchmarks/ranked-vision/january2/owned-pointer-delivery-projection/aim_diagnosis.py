"""Follow recorded Kite Crossing targets from the review picture to input delivery."""

from collections import Counter
from dataclasses import dataclass
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from statistics import median
import sys
from zipfile import ZipFile

import numpy as np
from PIL import Image, ImageFilter


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
sys.path.insert(0, str(ROOT))
from experiments.kaggle_ranked_vision.owned_policy.pointer_review.portable import components


STUDY = ROOT / ".state/kaggle-owned-moving-target-transfer-20270102/pointing-transfer"
CASE = STUDY / "kites/capture/holdout"
HORIZONTAL_PX_PER_FRAME = 215 / 20


@dataclass(frozen=True)
class PaintedKite:
    x: float
    y: float
    radius: float


def frames(path):
    return {row["frame"]: row for row in (json.loads(line) for line in path.read_bytes().splitlines())}


def painted_kites(photo):
    with Image.open(BytesIO(photo)) as image:
        red, green, blue = np.asarray(image.convert("RGB"), dtype=np.int16).transpose(2, 0, 1)
    bright = (green >= 171) & (green >= red+75) & (green >= blue+55)
    # The dark center rib divides the same filled kite into two visible halves.
    mask = np.asarray(Image.fromarray(bright.astype(np.uint8)*255).filter(ImageFilter.MaxFilter(5))) > 0
    out = []
    for left, top, right, bottom in components(mask):
        height, width = bottom-top, right-left
        if 17 <= width <= 55 and 24 <= height <= 60 and left > 1 and right < mask.shape[1]-1:
            radius = (width-4)/2
            out.append(PaintedKite((left+right-1)/2, top+2+(height-4)/2.22, radius))
    return out


def match(earlier, later, frames_apart, direction=None):
    distance = HORIZONTAL_PX_PER_FRAME * frames_apart
    possibilities = []
    for point in later:
        dx, dy = point.x-earlier.x, point.y-earlier.y
        if (abs(point.radius-earlier.radius) > 4 or abs(dy) > 6.5*frames_apart+4
                or abs(abs(dx)-distance) > 5 or (direction and dx*direction <= 0)):
            continue
        possibilities.append(point)
    return possibilities[0] if len(possibilities) == 1 else None


def distance(x, y, center):
    return abs(x-center.x) + .9*abs(y-center.y)


def audit_arm(arm, verified_hits):
    folder = CASE / arm
    ledger = frames(folder / "turns.jsonl")
    record = json.loads((folder / "receipt.json").read_bytes())
    for name, identity in record["files"].items():
        if sha256((folder/name).read_bytes()).hexdigest() != identity:
            raise ValueError(f"The original game receipt differs in {name}")
    viewport = (1280, 800)
    timed = sorted(ledger)
    details = []
    with ZipFile(folder / "cameras.zip") as archive:
        decoded = {}

        def picture(frame):
            if frame not in decoded:
                raw = archive.read(f"{frame:05d}.jpg")
                if sha256(raw).hexdigest() != ledger[frame]["jpeg_sha256"]:
                    raise ValueError("The target position lacks an original JPEG")
                decoded[frame] = painted_kites(raw)
            return decoded[frame]

        for stamp, turn in ledger.items():
            reply, direct = turn["reply"], turn["delivered"]
            metadata = reply["meta"].get("pointer_review")
            ack = direct["receipt"]
            if not (metadata and reply["tool"] == direct["tool"] == "click" and ack.get("ok") is True
                    and reply["params"] == direct["params"]):
                continue
            source = int(metadata["source_frame"])
            applied = ack["frame"]
            x, y = (reply["params"][axis] for axis in ("x", "y"))
            aim = dict(issued=stamp, delivered=applied, counted_received=ack["received_frame"],
                       run_at_receipt=ack["run_frame"], source=source, point=[x, y],
                       delay=applied-stamp, independently_scored=stamp in verified_hits)
            details.append(aim)
            if source not in ledger or not 0 < stamp-source <= 12:
                aim["diagnosis"] = "missing_source_timing"
                continue
            cx, cy = (scale * value for scale, value in zip(viewport, metadata["pictured_center"], strict=True))
            options = [item for item in picture(source) if distance(cx, cy, item) <= item.radius+6]
            if len(options) != 1:
                aim["diagnosis"] = "wrong_source_shape" if not options else "ambiguous_source_shape"
                continue
            start = options[0]
            current = match(start, picture(stamp), stamp-source)
            if current is None:
                aim["diagnosis"] = "ambiguous_at_issuance"
                continue
            if stamp in verified_hits:
                aim["diagnosis"] = "scored_target"
                continue
            later = next((frame for frame in timed if frame >= applied and frame-stamp <= 12), None)
            if later is None or not stamp < applied <= later:
                aim["diagnosis"] = "missing_delivery_picture"
                continue
            direction = 1 if current.x > start.x else -1
            after = match(current, picture(later), later-stamp, direction)
            if after is None:
                aim["diagnosis"] = "ambiguous_at_delivery"
                continue
            span = (applied-stamp)/(later-stamp)
            estimate = PaintedKite(current.x+span*(after.x-current.x), current.y+span*(after.y-current.y), current.radius)
            at_issuance, at_delivery = distance(x, y, current), distance(x, y, estimate)
            aim.update(source_center=[start.x, start.y], issued_center=[current.x, current.y],
                       delivery_center=[estimate.x, estimate.y], x_lag=(estimate.x-x)*direction,
                       issued_error=at_issuance, delivery_error=at_delivery, radius=current.radius,
                       cameras={str(f): ledger[f]["jpeg_sha256"] for f in (source, stamp, later)})
            if at_issuance <= current.radius+2 and at_delivery > current.radius+2 and aim["x_lag"] > 0:
                aim["diagnosis"] = "target_moved_after_issuance"
            elif at_delivery > current.radius+2 and aim["x_lag"] > 0 and at_delivery > at_issuance:
                aim["diagnosis"] = "already_trailing_at_issuance"
            elif at_delivery <= current.radius-3:
                aim["diagnosis"] = "visible_prediction_inside_without_score"
            else:
                aim["diagnosis"] = "other_geometry"
    return dict(receipt=sha256((folder/"receipt.json").read_bytes()).hexdigest(), clicks=len(details),
                counts=dict(Counter(row["diagnosis"] for row in details)),
                median_delay=median(row["delay"] for row in details), examples=details)


def audit():
    original = (STUDY / "comparison.json").read_bytes()
    comparison = json.loads(original)["kite_crossing"]
    arms = {arm: audit_arm(arm, {row["issued"] for row in score["corrections"] if "pictured_gain" in row})
            for arm, score in comparison["arms"].items()}
    result = dict(comparison=sha256(original).hexdigest(), seed=comparison["seed"], arms=arms,
                  method="Identify solid bright green shapes on original pictures. Associate their visible centers "
                         "using the authored horizontal speed and bounded vertical motion. Use the picture at "
                         "the acknowledged application frame, interpolating to that grid frame if it has no "
                         "decision picture. The geometry is independent of the scoring counter.")
    path = STUDY / "aim-diagnosis-delivery.json"
    if path.exists():
        if json.loads(path.read_bytes()) != result:
            raise ValueError("The frozen geometry audit differs")
    else:
        with path.open("x") as stream:
            json.dump(result, stream, indent=2, allow_nan=False)
            stream.write("\n")
    return result


if __name__ == "__main__":
    for arm, result in audit()["arms"].items():
        print(arm, result["clicks"], result["median_delay"], result["counts"], flush=True)
