"""Verify the Ubuntu pointing captures against cameras, actions and receipts."""

from argparse import ArgumentParser
from datetime import datetime
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from PIL import Image, ImageFilter, ImageOps

from live import digest, jam, pictured_scores, read
from ubuntu import STUDY
from experiments.kaggle_scoring.owned_policy.audit import acknowledged, delivery, rows


KITE_LABEL = re.compile(r"(?i:Best)\s+([0-9OoIl]+)")
KITE_DIGITS = str.maketrans("OoIl", "0011")


def kite_score(photos, viewport, corrections):
    sys.path.insert(0, str(pictured_scores.VISION / "moving_clicks/warmed"))
    from moth_score import recognize

    engine = pictured_scores.OUT / "score_text"
    anchors = {}
    with TemporaryDirectory() as directory:
        scratch = Path(directory)
        paths = {}
        for frame, photo in photos.items():
            identity = sha256(photo).hexdigest()
            path = scratch / f"{identity}.jpg"
            if not path.exists():
                path.write_bytes(photo)
            paths[identity], anchors[frame] = path, identity
        recognized = recognize(paths, viewport, engine, scratch)
    readings = {}
    for frame, identity in anchors.items():
        row = recognized[identity]
        matches = [(int(match[1].translate(KITE_DIGITS)), text) for text in row["text"]
                   if (match := KITE_LABEL.fullmatch(text.strip()))]
        if len(matches) == 1:
            score, text = matches[0]
            readings[frame] = dict(points=score, frame=frame, jpeg_sha256=identity, text=text,
                                   crop_sha256=row["crop_sha256"])
    timeline = list(photos)
    succeeding = dict(zip(timeline, timeline[1:]))
    for correction in corrections:
        before = readings.get(correction["applied"])
        after = readings.get(succeeding.get(correction["applied"]))
        if before and after and after["points"] == before["points"] + 1:
            correction["pictured_gain"] = dict(frame=after["frame"], score=after["points"], jpeg=after["jpeg_sha256"])
    maximum = max((row["points"] for row in readings.values()), default=None)
    witnesses = [row for row in readings.values() if row["points"] == maximum]
    terminal = None
    if len(witnesses) == 1 and witnesses[0]["frame"] == timeline[-1]:
        last = next((row for row in corrections if row.get("pictured_gain", {}).get("frame") == timeline[-1]), None)
        if last is not None:
            terminal = dict(issued=last["issued"], applied=last["applied"], receipt=last["receipt"],
                            before=readings[last["applied"]], after=witnesses[0])
    reading = dict(points=maximum if len(witnesses) >= 2 or terminal is not None else None, upper_reading=maximum,
                   witnesses=witnesses[:8], recognized=len(readings), retained=len(photos))
    return reading | ({"terminal_confirmation": terminal} if terminal else {})


def juno_score(photos, viewport):
    width, height = viewport
    box = (7 * width // 16, height // 20, 9 * width // 16, height // 9)
    engine = pictured_scores.OUT / "score_text"
    with TemporaryDirectory() as directory:
        pictures = {}
        for frame, data in photos.items():
            with Image.open(BytesIO(data)) as image:
                hud = image.crop(box).convert("L")
            # Thin scenery strokes can be read as a trailing digit beside the HUD.
            crop = ImageOps.autocontrast(hud.filter(ImageFilter.MinFilter(3)).filter(ImageFilter.MaxFilter(3)))
            name = sha256(crop.tobytes()).hexdigest()
            path = Path(directory) / (name + ".png")
            if not path.exists():
                crop.save(path)
            pictures[frame] = path
        paths = list(dict.fromkeys(pictures.values()))
        scores = {}
        for offset in range(0, len(paths), 70):
            result = subprocess.check_output([str(engine), *map(str, paths[offset:offset + 70])], text=True)
            for value in map(json.loads, result.splitlines()):
                found = [int(text.strip()) for text in value["text"] if re.fullmatch(r"-?\d{1,6}", text.strip())]
                if len(found) == 1:
                    scores[value["file"]] = found[0]
    seen = {frame: scores[path.name] for frame, path in pictures.items() if path.name in scores}
    if not seen:
        return dict(points=None, recognized=0, witnesses=[])
    high = max(seen.values())
    witness = [dict(frame=frame, score=score, jpeg_sha256=sha256(photos[frame]).hexdigest())
               for frame, score in seen.items() if score == high]
    return dict(points=high, recognized=len(seen), witnesses=witness)


def capture(work, game, arm, plan, runtime):
    path = work / "capture" / game / arm
    receipt = read(path / "receipt.json")
    case, player = plan["games"][game], plan["arms"][arm]
    expected = dict(registration=digest(work / "registration.json"), notebook=player["sha256"], game=game, arm=arm,
                    seed=case["seed"], labels_withheld=True, affinity=plan["lanes"][case["lane"]]["cpus"],
                    runtime=digest(work / "runtime.json"))
    if (any(receipt[key] != value for key, value in expected.items())
            or datetime.fromisoformat(receipt["started_utc"]) < datetime.fromisoformat(plan["registered_utc"])
            or runtime["registration"] != expected["registration"] or not runtime["os"].startswith("Ubuntu")):
        raise ValueError("Capture identity, clock or runtime differs from the enrolled Ubuntu run")
    for name, identity in receipt["files"].items():
        jam.bind(path / name, identity)
    for name, identity in player["installed"].items():
        jam.bind(path / "participant" / name, identity)
    listener = read(path / "participant/listening.json")
    gateway = read(path / "gateway.json")
    if listener["notebook_sha256"] != player["sha256"] or gateway["seed"] != case["seed"]:
        raise ValueError("The listening notebook or resulting game seed differs")
    turns = rows(path / "turns.jsonl")
    inputs = delivery(turns, case["seconds"], gateway)
    with ZipFile(path / "cameras.zip") as archive:
        names = [f"{row['frame']:05d}.jpg" for row in turns]
        if archive.namelist() != names:
            raise ValueError("A frame is missing from the organizer camera archive")
        photos = {row["frame"]: archive.read(name) for row, name in zip(turns, names, strict=True)}
    corrections = []
    for row in turns:
        frame, reply = row["frame"], row["reply"]
        if sha256(photos[frame]).hexdigest() != row["jpeg_sha256"]:
            raise ValueError("An organizer camera changed")
        proof = reply["meta"].get("pointer_review")
        ack = row["delivered"]["receipt"]
        if proof and acknowledged(ack, reply):
            if reply["tool"] != "click" or proof["source_frame"] not in photos:
                raise ValueError("An accepted correction lost its original camera")
            entry = dict(source=proof["source_frame"], issued=frame, applied=ack["frame"],
                         proof=proof, params=reply["params"], receipt=ack)
            if projection := proof.get("delivery_projection"):
                if (projection["issuance_frame"] != frame or projection["delivery_frame"] != frame + plan["decision_grid"]
                        or projection["target"] != [reply["params"]["x"], reply["params"]["y"]]):
                    raise ValueError("A projected click differs from its organizer receipt")
            corrections.append(entry)
    if (path / "opening.jpg").read_bytes() != photos[turns[0]["frame"]]:
        raise ValueError("The opening differs from the delivered camera")
    official = gateway["render_stats"]["best_by_minute"][-1]
    if game == "kite_crossing":
        independent = kite_score(photos, case["viewport"], corrections)
    elif game == "moth_watch":
        independent = pictured_scores.grade_moth(path, case, turns, photos, corrections)["independent"]
    else:
        independent = juno_score(photos, case["viewport"])
    matches = sum("pictured_gain" in row for row in corrections)
    projected_hits = sum("pictured_gain" in row and bool(row["proof"].get("delivery_projection"))
                         and row["proof"]["delivery_projection"]["delivery_frame"] == row["applied"] for row in corrections)
    cameras = {str(row["frame"]): row["jpeg_sha256"] for row in turns}
    decisions = [[row["frame"], row["reply"]["tool"], row["reply"]["params"]] for row in turns]
    witnessed = [row for row in corrections if "pictured_gain" in row and row["applied"] in photos]
    preferred = [row for row in witnessed
                 if row["proof"].get("delivery_projection", {}).get("delivery_frame") == row["applied"]]
    proof = None
    if witnessed:
        first = (preferred or witnessed)[0]
        names = {"source": first["source"], "issuance": first["issued"], "application": first["applied"],
                 "score": first["pictured_gain"]["frame"]}
        images = {}
        for kind, frame in names.items():
            target = work / f"{game}-{arm}-{kind}.jpg"
            data = photos[frame]
            if not target.exists():
                target.write_bytes(data)
            jam.bind(target, cameras[str(frame)])
            images[kind] = dict(frame=frame, file=target.name, sha256=cameras[str(frame)])
        proof = dict(action=first, pictures=images)
    return dict(official=official, independent=independent, inputs=inputs, opening=turns[0]["jpeg_sha256"],
                confirmed_pointer_corrections=len(corrections), pictured_hits=matches, pictured_projected_hits=projected_hits,
                projected_clicks=sum(bool(row["proof"].get("delivery_projection")) for row in corrections),
                timing_match=sum(row["proof"].get("delivery_projection", {}).get("delivery_frame") == row["applied"]
                                 for row in corrections),
                witness=proof, receipt=digest(path / "receipt.json"), camera_sequence=cameras, decision_sequence=decisions)


def audit(work):
    plan, runtime = (read(work / name) for name in ("registration.json", "runtime.json"))
    scored = {game: {arm: capture(work, game, arm, plan, runtime) for arm in plan["arms"]} for game in plan["games"]}
    report = dict(registration=digest(work / "registration.json"), runtime=runtime, games=scored)
    jam.seal(work / "audited.json", report)
    for game, arms in scored.items():
        print(game, {arm: dict(raw=row["official"], pictured=row["independent"]["points"],
                               slots=row["inputs"]["missed_slots"], hits=row["pictured_hits"],
                               projected_hits=row["pictured_projected_hits"], followups=row["inputs"]["confirmed_followups"])
                     for arm, row in arms.items()}, flush=True)
    return report


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("work", nargs="?", type=Path, default=STUDY / "ubuntu-exact-v2")
    audit(cli.parse_args().work)
