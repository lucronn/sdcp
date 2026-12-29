"""Render registered development and independent replays for the revised player."""
from argparse import ArgumentParser
from bisect import bisect_right
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import subprocess
import sys
from tempfile import NamedTemporaryFile

from PIL import Image, ImageDraw


BASE = Path(__file__).resolve().parents[1] / "independent/film.py"
assert sha256(BASE.read_bytes()).hexdigest() == "949755be86dc01cb74731ffb45ea7287a512542e352baeb39332e7cc1dabfcb4"
film = run_path(str(BASE))
SIZE, FPS = film["SIZE"], film["FPS"]
caption, picture = film["caption"], film["picture"]
WHITE, MUTED, MATTE, RULE = (film[key] for key in ("WHITE", "MUTED", "MATTE", "RULE"))
LIME, GOLD, SKY = film["LIME"], film["GOLD"], film["SKY"]
BOOKS = dict(film["BOOKS"], trial="01233e9ca79676aa94bf68ad7f721e0037347042af6629c8a5882a3f81e92e14")
PANELS = dict(film["PANELS"], trial=(946, 708, "Revised", LIME))
REGISTRATIONS = {
    "rematch": "00b4410af3382b6c551c74d53e73715b860166cd48ea61bb9c032d2f9ff6ded8",
    "new": "e9bdddb0fe939a13d88c3ff4a252eb676285bb17f533077b2241e7d8d0c20229",
}
GOALS = {
    "rematch": film["GOALS"],
    "new": dict(film["GOALS"], runner=("Jump over freight boxes on the train roof.", "Boxes cleared"),
                columns=("Drop a disc into a column. Try to line up four.", "Discs placed")),
}


def page(faces, series, heading, detail):
    frame = film["page"](faces, heading, detail)
    if series == "rematch":
        label, color = "DEVELOPMENT REMATCH", GOLD
    else:
        label, color = "NEW INDEPENDENT GAMES", SKY
    caption(frame, faces, 408, 44, label, "label", color)
    return frame


def overview(faces, series, cases, cameras):
    if series == "rematch":
        heading = "Can SDCP score on the six games it missed?"
        detail = "I revised the player after six zeroes. The #389 and #397 recordings are from the original test."
    else:
        heading = "Can the revised player handle six new games?"
        detail = "Three versions of SDCP tried each game once, with the same opening and 30 seconds to play."
    frame = page(faces, series, heading, detail)
    caption(frame, faces, 1814, 44, "REVISED    /    FIRST POINT OR LAST FRAME", "label", LIME, right=True)
    for i, (name, tracks) in enumerate(cameras.items()):
        x, y = 44 + 604 * (i % 3), 210 + 450 * (i // 3)
        trial = tracks["trial"]
        point = trial.card["first_point_frame"]
        photo = picture(trial.frames[point or len(trial.frames)])
        frame.paste(photo.resize((560, 350), Image.Resampling.LANCZOS), (x, y))
        caption(frame, faces, x, y + 398, cases[name]["registry"]["title"], "name", width=365)
        label = f"{point / FPS:g} s" if point else "No point"
        caption(frame, faces, x + 560, y + 398, label, "name", LIME if point else MUTED, 195, right=True)
    caption(frame, faces, 42, 1150,
            "The gold panel shows a separate script checking that each game can start and award a point.", "body")
    return frame


def camera(folder, card):
    track = film["Track"](folder, card)
    # The original camera caption gives the drop destination. Show the pickup too.
    track.drops = {}
    if card["calls"].get("drag"):
        for raw in (folder / "turns.jsonl").read_bytes().splitlines():
            row = json.loads(raw)
            if row["tool"] == "drag":
                p = row["params"]
                track.inputs[row["frame"]] = f"Drag {p['x']}, {p['y']}"
                track.drops[row["frame"]] = f"to {p['x2']}, {p['y2']}"
    return track


def panel(frame, faces, role, track, tick):
    x, y, title, accent = PANELS[role]
    shown = min(tick, len(track.frames))
    active = bisect_right(track.ticks, shown)
    points = bisect_right(track.points, shown)
    if tick > shown:
        assert role == "proof"
        title += f"  ·  held at {shown / FPS:g} s"
    caption(frame, faces, x, y - 16, title, "name", accent, 505)
    actions = "input" if active == 1 else "inputs"
    unit = "point" if points == 1 else "points"
    caption(frame, faces, x + 868, y - 16, f"{active} {actions}    /    {points} {unit}",
            "data", WHITE, 350, right=True)
    frame.paste(picture(track.frames[shown]), (x, y))
    ImageDraw.Draw(frame).rectangle((x + 640, y, x + 867, y + 399), fill=MATTE)
    left = x + 657
    caption(frame, faces, left, y + 39, "LAST INPUT", "label", MUTED)
    if active:
        latest = track.ticks[active - 1]
        caption(frame, faces, left, y + 78, track.inputs[latest], "detail", WHITE, 198)
        if latest in track.drops:
            caption(frame, faces, left, y + 109, track.drops[latest], "detail", WHITE, 198)
        when = 142 if latest in track.drops else 113
        caption(frame, faces, left, y + when, f"at {latest / FPS:g} s", "detail", MUTED)
    else:
        caption(frame, faces, left, y + 78, "None", "data", WHITE)
    for offset, label, field in ((194, "STARTED", "entry_frame"), (308, "FIRST POINT", "first_point_frame")):
        stamp = track.card[field]
        seen = stamp is not None and stamp <= shown
        caption(frame, faces, left, y + offset, label, "label", MUTED)
        caption(frame, faces, left, y + offset + 44, f"{stamp / FPS:g} s" if seen else "—",
                "name", accent if seen else MUTED)


def outcome(tracks):
    if all(tracks[role].card["active"] == 0 for role in BOOKS):
        return "All three players waited through all 149 turns."
    trial = tracks["trial"]
    if trial.points:
        return f"The revised player earned its first point at {trial.points[0] / FPS:g} s."
    if not trial.ticks:
        return "The revised player sent no input."
    if trial.card["entry_frame"] and len(trial.ticks) == 1:
        return "The revised player started the game and sent no further input."
    return "The revised player finished without a point."


def clip(faces, series, case, tracks):
    players = [tracks[role] for role in BOOKS]
    assert all((p.card["steps"], len(p.frames), p.card["receipts"]) == (149, 596, 148) for p in players)
    base = page(faces, series, case["registry"]["title"], GOALS[series][case["game"]][0])
    proof = tracks["proof"]
    opening_end = max(52, proof.points[0] + 6)
    assert proof.card["entry_frame"] < proof.points[0] <= opening_end <= len(proof.frames)
    # Align the accelerated section to the 4-frame decision grid so every input appears.
    opening_end += -opening_end % 4
    speed = 12 if all(not p.points and not any(t > opening_end for t in p.ticks) for p in players) else 4
    ticks = list(range(4, opening_end + 1)) + list(range(opening_end + speed, 596, speed)) + [596]
    assert all(set(track.ticks).issubset(ticks) for track in tracks.values())
    guide = "The left light confirms a start. The middle lights count points, up to eight."
    for tick in ticks:
        frame = base.copy()
        mode = "OPENING AT 1×" if tick <= opening_end else f"CONDENSED REPLAY AT {speed}×"
        caption(frame, faces, 1814, 44, mode, "label", MUTED, right=True)
        caption(frame, faces, 1814, 116, f"{tick / FPS:.2f} s   /   30 s", "clock", right=True)
        for role, track in tracks.items():
            panel(frame, faces, role, track, tick)
        draw = ImageDraw.Draw(frame)
        draw.rectangle((42, 1132, 1814, 1137), RULE)
        draw.rectangle((42, 1132, 42 + round(1772 * tick / 600), 1137), LIME)
        caption(frame, faces, 42, 1180, outcome(tracks) if tick == 596 else guide, "detail", MUTED)
        yield frame, 35 if tick == 596 else 1


def summary(faces, series, cases, cameras, report):
    scored = len(report["progress"]["trial"])
    frame = page(faces, series, f"The revised player scored in {scored} of 6 games",
                 "A point requires a visible result after a player input. Each game counts up to eight points.")
    caption(frame, faces, 1814, 44, "FINAL SCORES    /    30 SECONDS PER PLAYER", "label", MUTED, right=True)
    draw = ImageDraw.Draw(frame)
    columns = {"proof": (951, "CHECK"), "ranked": (1236, "#389"),
               "reference": (1521, "#397"), "trial": (1806, "REVISED")}
    caption(frame, faces, 42, 238, "GAME", "label", MUTED)
    caption(frame, faces, 408, 238, "WHAT COUNTS", "label", MUTED)
    for role, (x, label) in columns.items():
        caption(frame, faces, x, 238, label, "data", PANELS[role][3], right=True)
    for i, (name, tracks) in enumerate(cameras.items()):
        y = 308 + i * 78
        draw.line((42, y - 52, 1814, y - 52), RULE, 2)
        caption(frame, faces, 42, y, cases[name]["registry"]["title"], "name", width=355)
        caption(frame, faces, 408, y, GOALS[series][name][1], "body", MUTED, 385)
        for role, (x, _) in columns.items():
            text = film["value"](tracks[role].card)
            caption(frame, faces, x, y, text, "name", PANELS[role][3], 274, right=True)
    draw.rectangle((42, 745, 1814, 920), MATTE)
    for y, label, field in ((813, "Games started", "entry_frame"), (887, "Games with points", "score")):
        caption(frame, faces, 65, y, label, "name")
        for role, (x, _) in columns.items():
            total = sum(bool(tracks[role].card[field]) for tracks in cameras.values())
            caption(frame, faces, x, y, f"{total} / 6", "name", PANELS[role][3], 250, right=True)
    for y, role, number, totals in ((1004, "reference", 397, report["outcomes"]),
                                   (1070, "ranked", 389, report["vs_ranked"])):
        caption(frame, faces, 42, y, f"Revised vs #{number}", "name")
        line = f"{totals['trial']} higher      /      {totals['tie']} tied      /      {totals[role]} lower"
        caption(frame, faces, 408, y, line, "name", LIME)
    caption(frame, faces, 42, 1150, "Idle means the player sent no input during the entire round.", "body", MUTED)
    return frame


def scenes(lab, faces, series, plan, controls, results):
    cases = plan["cases"]
    assert tuple(cases) == tuple(results["games"]) == tuple(GOALS[series])
    cameras = {}
    for name in cases:
        cards = dict(proof=controls[name], **results["games"][name]["players"])
        cameras[name] = {role: camera(lab / "pairs" / f"{name}-{role}", card) for role, card in cards.items()}
    yield overview(faces, series, cases, cameras), 130
    for name, case in cases.items():
        yield from clip(faces, series, case, cameras[name])
    yield summary(faces, series, cases, cameras, results), 190


def render(lab, benchmarks, kit, output, registration, series):
    if registration != REGISTRATIONS[series]:
        raise ValueError("Use the registration for the selected series")
    judge = run_path(str(lab / "grade.py"))
    read, digest = judge["read"], judge["digest"]
    results = judge["compare"](lab, benchmarks, kit, registration)
    assert results == read(lab / "results.json")
    plan = read(lab / "registration.json")
    assert plan["books"] == BOOKS and plan["fps"] == FPS
    if series == "rematch":
        original = benchmarks / "round-entry/fresh/results.json"
        assert digest(original) == "7f784c011a94e789c688718367e645719cba0fa3c1e2aad2f0507e45e5447344"
        prior = read(original)["games"]
        for name, game in results["games"].items():
            for role in ("ranked", "reference"):
                assert game["players"][role] == prior[name]["players"][role]
    controls = read(lab / "controls.json")["observations"]
    faces = film["fonts"](benchmarks)
    count = 0
    with NamedTemporaryFile(dir=output.parent, prefix=output.stem + ".", suffix=".mp4") as temp:
        cmd = ["ffmpeg", "-v", "error", "-nostdin", "-y", "-filter_threads", "1",
               "-threads", "1", "-f", "rawvideo", "-pix_fmt", "rgb24",
               "-s", f"{SIZE[0]}x{SIZE[1]}", "-r", str(FPS), "-i", "pipe:0", "-an", "-c:v", "libx264",
               "-threads", "2", "-preset", "veryfast", "-crf", "17", "-pix_fmt", "yuv420p",
               "-movflags", "+faststart", temp.name]
        with subprocess.Popen(cmd, stdin=subprocess.PIPE) as encoder:
            with encoder.stdin as stream:
                for frame, repeat in scenes(lab, faces, series, plan, controls, results):
                    raw = frame.tobytes()
                    for _ in range(repeat):
                        stream.write(raw)
                    count += repeat
        if encoder.returncode:
            raise SystemExit(encoder.returncode)
        output.hardlink_to(temp.name)
    return dict(series=series, size=SIZE, frames=count, fps=FPS, seconds=count / FPS,
                bytes=output.stat().st_size, sha256=digest(output), registration=registration,
                controls=plan["controls"], results=digest(lab / "results.json"))


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("lab", "benchmarks", "kit", "output"):
        cli.add_argument(name, type=lambda path: Path(path).resolve())
    cli.add_argument("--registration", required=True)
    cli.add_argument("--series", choices=REGISTRATIONS, required=True)
    options = cli.parse_args()
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode) or options.output.exists():
        cli.error("Use python -I -B with assertions and a fresh output path")
    print(json.dumps(render(**vars(options)), indent=2))
