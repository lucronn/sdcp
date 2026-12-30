"""Draw one verified tap/skip comparison, in the order fixed before the captures."""
from argparse import ArgumentParser
from hashlib import file_digest, sha256
from io import BytesIO
import json
from pathlib import Path
import sys
import tarfile

from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parent))
import study


def check(condition, message):
    if not condition:
        raise ValueError(message)


def read_card(path, pin):
    data = path.read_bytes()
    check(sha256(data).hexdigest() == pin, f"Changed {path.name}")
    return json.loads(data)


def select(plan, report):
    positions = []
    check(set(plan["names"]) == set(report["games"]), "Incomplete game panel")
    for game in plan["names"]:
        rows = report["games"][game]["decisions"]
        check(set(rows) == {str(frame) for frame in plan["frames"]}, "Incomplete decision panel")
        for frame in plan["frames"]:
            best = rows[str(frame)]["horizons"]["10"]["best"]
            difference = best["tap"]["points"] - best["skip"]["points"]
            label = "tap" if difference > 0 else "skip" if difference < 0 else "tie"
            check(best["label"] == label and best["tap_minus_skip"] == difference, "Incorrect primary label")
            positions.append((game, frame, difference))
    for game, frame, difference in positions:
        if difference:
            return game, frame, "First 10-second non-tie in registered order"
    return *positions[0][:2], "First registered decision. All 10-second scores tied."


def camera(folder, role, archive_card, card, frames):
    archive = folder / "pictures.tar.xz"
    with archive.open("rb") as stream:
        check(file_digest(stream, "sha256").hexdigest() == archive_card["sha256"], "Wrong camera archive")
    check(archive.stat().st_size == archive_card["bytes"], "Wrong archive size")
    timeline, requested, images = [], set(), {}
    with tarfile.open(archive, "r|xz") as tar:
        for entry in tar:
            if entry.name == f"{role}/pictures.json":
                check(not timeline and entry.isfile(), "Invalid camera index")
                raw = tar.extractfile(entry).read()
                check(sha256(raw).hexdigest() == card["evidence"]["pictures.json"], "Wrong picture ledger")
                packets = json.loads(raw)
                check(len(packets) == 299, "Incomplete camera ledger")
                for tick, packet in enumerate(packets, 1):
                    check(packet["frame"] == 4*tick and packet["image"] == packet["recent"][-1][1],
                          "Wrong decision picture")
                    for frame, (seconds, key) in zip(range(4*tick-3, 4*tick+1), packet["recent"], strict=True):
                        check(seconds == frame/20, "Wrong picture clock")
                        timeline.append(key)
                requested = {f"pictures/{timeline[f-1]}.jpg" for f in frames}
            elif entry.name in requested:
                key = Path(entry.name).stem
                check(key not in images and entry.isfile(), "Repeated or invalid picture")
                data = tar.extractfile(entry).read()
                check(sha256(data).hexdigest() == key, "Picture differs from camera ledger")
                with Image.open(BytesIO(data)) as source:
                    check(source.format == "JPEG" and source.size == (640, 400), "Unexpected original camera size")
                    images[key] = source.convert("RGB")
    check(len(timeline) == 1196 and len(images) == len(requested), "Missing evidence picture")
    return timeline, images


def confirmed(card, timeline, horizon, witness):
    # The record becomes eligible at its second consecutive picture.
    record = next(r for r in reversed(card["scores"]["60"]["records"]) if r["frame"] <= horizon)
    check(all(witness[k] == record[k] for k in ("frame", "points", "counter")), "Wrong score or confirmation time")
    f = record["frame"]
    check(f >= 2 and timeline[f-2:f] == witness["jpegs"], "Confirmation pictures differ from results.json")


def evidence(benchmarks, results):
    data = (results / "results.json").read_bytes()
    report = json.loads(data)
    plan = study.registration(benchmarks)
    freeze = sha256((json.dumps(plan, indent=2) + "\n").encode()).hexdigest()
    check(report["freeze"] == freeze, "Wrong study registration")
    name, frame, rule = select(plan, report)
    game = report["games"][name]
    registered = plan["games"][name]
    row = game["decisions"][str(frame)]
    delivery, end = frame + 4, frame + 204
    check(row["decision_frame"] == frame and row["delivery_frame"] == delivery
          and row["horizons"]["10"]["last_frame"] == end, "Unregistered horizon")
    check(game["panel"] == registered["panel"] and game["seed"] == registered["seed"], "Wrong registered game")
    timer = benchmarks / "round-entry" / game["panel"] / "games" / name
    omit = results / "games" / name / str(frame)
    check(game["reference_result"] == registered["result"] and game["reference_archive"] == registered["archive"],
          "Unregistered reference")
    original = read_card(timer / "result.json", game["reference_result"])
    changed = read_card(omit / "capture.json", row["capture"])
    check(original["game"] == changed["game"] == name and changed["frame"] == frame
          and changed["role"] == "omit" and changed["freeze"] == freeze, "Wrong omission recording")
    baseline, best = row["baseline"], row["horizons"]["10"]["best"]
    recordings = {}
    proof = dict(selection=rule, game=name, seed=game["seed"], run_results=sha256(data).hexdigest(),
                 decision_frame=frame, effective_frame=delivery, last_frame=end, archives={})
    for action, folder, role, receipt, card, archive_pin in (
            ("tap", timer, "periodic", original, original["players"]["periodic"], game["reference_archive"]),
            ("skip", omit, "omit", changed, changed["card"], row["archive"])):
        record = best[action]
        check(receipt["archive"]["sha256"] == archive_pin, "Changed archive pin")
        frames = {frame, delivery, end, baseline["frame"]-1, baseline["frame"], record["frame"]-1, record["frame"]}
        timeline, images = camera(folder, role, receipt["archive"], card, frames)
        check(timeline[frame-4:frame] == row["history_jpegs"] and timeline[delivery-1] == row["delivery_jpeg"],
              "Decision or delivery picture differs from results.json")
        confirmed(card, timeline, delivery, baseline)
        confirmed(card, timeline, end, record)
        recordings[action] = timeline, images
        proof["archives"][action] = dict(archive=archive_pin, ledger=card["evidence"]["pictures.json"],
                                         frames={str(f): timeline[f-1] for f in sorted(frames)})
    check(recordings["tap"][0][:delivery] == recordings["skip"][0][:delivery], "Different pre-delivery pictures")
    panels = []
    for action, when, score in (("tap", frame, baseline), ("tap", end, best["tap"]), ("skip", end, best["skip"])):
        timeline, pictures = recordings[action]
        panels.append((pictures[timeline[when-1]], pictures[score["jpegs"][1]], score))
    return proof, panels


def render(proof, panels, fonts, output):
    width, height = 1488, 930
    page = "#F8F5ED"
    ink, muted, rule = "#172D31", "#445D60", "#C1CBC2"
    colors = (ink, "#06695F", "#98451E")
    names = dict(jumpon="JUMP ON", descents="DESCENT S")
    name = names.get(proof["game"], proof["game"].upper())
    f, delivery, end = (proof[k] for k in ("decision_frame", "effective_frame", "last_frame"))
    canvas = Image.new("RGB", (width, height), page)
    pen = ImageDraw.Draw(canvas)
    faces = dict(bold="dm-sans-bold.ttf", text="dm-sans.ttf", label="barlow-semibold.ttf")

    def write(x, y, label, size, face="text", color=ink, limit=1380):
        font = ImageFont.truetype(str(fonts / faces[face]), size)
        box = pen.textbbox((x, y), label, anchor="lt", font=font)
        check(x >= 0 and box[2] <= min(x+limit, width) and box[3] < height, f"Figure label overflows: {label}")
        pen.text((x, y), label, anchor="lt", font=font, fill=color)

    write(54, 37, f"Omitting one tap in {name}", 66, "bold")
    write(56, 121, f"The input took effect at {delivery/20:.2f} s. Every later command matched.", 33, color=muted)
    pen.line((54, 186, 1434, 186), fill=rule, width=2)
    titles = ("Before the decision", "Tap for 100 ms", "Skip the tap")
    for i, (screen, witness_image, score) in enumerate(panels):
        x = 54 + 469*i
        color = colors[i]
        write(x, 209, titles[i], 38, "bold", color, 442)
        timing = f"{f/20:.2f} s  ·  shared picture" if i == 0 else f"{end/20:.2f} s  ·  10 s after delivery"
        write(x+1, 264, timing, 25, "label", muted, 442)
        # Keep the full 380 × 380 game canvas, including both pictured counters.
        tile = screen.crop((130, 10, 510, 390)).resize((425, 425), Image.Resampling.NEAREST)
        canvas.paste(tile, (x, 307))
        pen.rectangle((x-1, 306, x+425, 732), outline=rule, width=1)
        cutoff = delivery if i == 0 else end
        points = score["points"]
        write(x, 755, f"{points} {'point' if points == 1 else 'points'}", 43, "bold", color, 425)
        write(x, 810, f"Best by {cutoff/20:.2f} s", 23, "label", ink, 425)
        # This strip comes from the original confirmation frame, which may precede the decision.
        strip = witness_image.crop((130, 10, 510, 34)).resize((380, 24), Image.Resampling.NEAREST)
        canvas.paste(strip, (x, 847))
        field = "current" if score["counter"] == "score" else "HI"
        write(x, 880, f"{field} counter confirmed at {score['frame']/20:.2f} s", 22, "label", muted, 425)
    canvas.save(output, format="PNG")


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for field in ("benchmarks", "results", "output"):
        cli.add_argument(field, type=Path)
    args = cli.parse_args()
    proof, panels = evidence(args.benchmarks, args.results)
    render(proof, panels, args.benchmarks.parent / "site/fonts", args.output)
    print(json.dumps(proof, indent=2))
