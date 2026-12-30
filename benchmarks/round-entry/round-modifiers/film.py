"""Compare the two JUMPON opening replies, then show synchronized fresh games."""
from argparse import ArgumentParser
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from runpy import run_path
import subprocess
import sys
from tempfile import TemporaryDirectory
from types import SimpleNamespace

from PIL import Image


FILM = "f5ff0baed4591f26b95625365afb8c8ff4ff63bb8d194f9e1683186db27c9b34"
FONT = "2a8e7f713ee79fbccdef3cef5c787aff47580299f7da60144961e7db2ec08211"
SOURCE = "b5ab493d4e79a3deb5aac0bb447e02d74e2be316c339bc48bdcbd2845cf0a35d"
DIAGNOSIS = "21f0ac25eb5c3b1775d81df3673d87ca085c0d3dfbd9cb51facc0e582dfd9cba"


def read(path, pin):
    data = path.read_bytes()
    assert sha256(data).hexdigest() == pin, path
    return json.loads(data)


def episode(film, reader, root, summary, case, role):
    name = case["game"]
    folder = root / "episodes" / name
    arm = summary["games"][name]["live"][role]
    report = read(folder / f"{role}.json", arm["report"])
    assert not arm["invalid"] and arm["archive"] == report["archive"]
    assert report["recorded"]["receipts"] == 298
    player, frames = reader.episode(root, summary, case, role, report, 1196)
    actions = film.requests(reader, folder, role, report, case["registry"], frames)
    # The reader checks through frame 1196. The edit chooses the last displayed frame.
    del player["shown_frame"], player["shown_sha256"]
    player["presses"] = report["recorded"]["calls"].get("press_key", 0)
    player["opening_sha256"] = sha256(frames[4]).hexdigest()
    return player, frames, actions


def replay(film, reader, bench, root, lock):
    prior = bench / "round-entry/score-intent"
    outcome = read(prior / "outcome.json", SOURCE)
    previous = read(prior / "freeze.json", outcome["freeze"])
    summary = read(prior / "summary.json", outcome["summary"])
    plan = read(prior / "registration.json", summary["registration"])
    diagnosis = read(prior / "diagnosis.json", DIAGNOSIS)
    assert diagnosis["summary"] == outcome["summary"]
    assert diagnosis["player"] == summary["players"]["candidate"] != lock["players"]["candidate"]
    reader.REVISIONS[diagnosis["player"]] = 61
    case = plan["games"]["jumpon"]
    camera, frames, actions = episode(film, reader, prior, summary, case, "candidate")
    edit = diagnosis["games"]["jumpon"]
    assert edit["original"] == list(actions[4]) == ["skip", {}]
    assert edit["reduced"] + " " + edit["removed"] == case["registry"]["description"]

    revisions = {}
    for revision, file in ((61, "old.json"), (62, "repaired.json")):
        pin = lock["reports"][file]
        report = read(root / file, pin)
        assert report["player"] == (diagnosis["player"] if revision == 61 else lock["players"]["candidate"])
        groups = report["sets"]
        assert groups.keys() == {"scoring-conditions", "score-intent"}
        assert groups["score-intent"]["source"] == SOURCE
        assert groups["scoring-conditions"]["source"] == previous["previous"]
        for group in groups.values():
            assert group["games"].keys() == plan["games"].keys()
            assert group["matched"] == sum(row["matched"] for row in group["games"].values())
        assert report["matched"] == sum(item["matched"] for item in groups.values())
        row = groups["score-intent"]["games"]["jumpon"]
        if row["matched"] == 299:
            assert row["timed"] == row["neutral"] and row["opening"]["timed"] == row["opening"]["neutral"]
        if revision == 61:
            recorded = json.dumps(list(actions.values()), sort_keys=True, separators=(",", ":"))
            assert row["timed"] == sha256(recorded.encode()).hexdigest()
            assert row["first_difference"] == 4 and row["first"] == row["opening"]
            assert row["opening"]["timed"] == edit["original"]
        revisions[str(revision)] = dict(player=report["player"], report=pin, matched=report["matched"],
                                         opening=row["opening"], timed=row["timed"], neutral=row["neutral"])
    return dict(source=SOURCE, diagnosis=DIAGNOSIS, camera=camera["report"], game="jumpon",
                frame=4, jpeg=camera["opening_sha256"], controls=case["registry"]["controls"],
                score_goal=edit["reduced"], retry=edit["removed"], without_retry=edit["edited"],
                revisions=revisions), frames[4]


def fresh(film, reader, bench, root, outcome, lock):
    summary = read(root / "summary.json", outcome["summary"])
    plan = read(root / "registration.json", summary["registration"])
    source = read(bench / "round-entry/one-key/registration.json", film.SOURCE)
    goals = read(root / "challenges.json", lock["challenges"])
    assert plan["freeze"] == summary["freeze"] == outcome["freeze"] and lock["source"] == film.SOURCE
    assert plan["players"] == summary["players"] == lock["players"]
    assert lock["players"]["parent"] == film.R50 != lock["players"]["candidate"]
    reader.REVISIONS[lock["players"]["candidate"]] = 62
    names = plan["names"]
    assert source["names"] == lock["games"] == names and len(names) == 6
    assert set(names) == plan["games"].keys() == summary["games"].keys()
    games, clips = {}, {}
    gains, active, both = [], [], []
    for name, goal in zip(names, goals, strict=True):
        case = plan["games"][name]
        registry = dict(source["games"][name]["registry"], description=goal)
        assert case["game"] == name and case["registry"] == registry
        game = dict(seed=case["seed"], goal=goal, controls=registry["controls"])
        pair = {}
        playing = 0
        for role, _, _ in film.SIDES:
            player, frames, actions = episode(film, reader, root, summary, case, role)
            game[role] = player
            pair[role] = frames, actions
            if player["presses"] and any(frame != frames[4] for frame in frames.values()):
                playing += 1
        assert pair["parent"][0][4] == pair["candidate"][0][4]
        if playing:
            active.append(name)
        if playing == 2:
            both.append(name)
        if game["parent"]["best_60s"] == 0 < game["candidate"]["best_60s"]:
            gains.append(name)
        games[name], clips[name] = game, pair
    # Show a recovered game and one in which both players move, when available.
    featured = [name for name in gains if name in active][:1]
    if both and not any(name in both for name in featured):
        featured.append(both[0])
    if not featured:
        featured = (active or names)[:1]
    return dict(summary=outcome["summary"], freeze=outcome["freeze"], players=lock["players"],
                registration=summary["registration"], games=games, zero_to_positive=gains,
                featured=featured), {name: clips[name] for name in featured}


def paste(canvas, jpeg, x, y):
    with Image.open(BytesIO(jpeg)) as picture:
        assert picture.size == (640, 400)
        canvas.paste(picture, (x, y))


def request(action):
    tool, params = action
    if tool == "skip":
        return "Skip"
    assert tool == "press_key" and params["key"] == "Space"
    return f'Space for {params["hold_ms"]:,} ms'


def opening(film, font, evidence, jpeg):
    old, new = (evidence["revisions"][rev]["opening"]["timed"] for rev in ("61", "62"))
    cards = [
        ("Why did revision 61 skip the start?", 12,
         ("Both sentences", old), ("First sentence only", evidence["without_retry"])),
        ("The game-over condition applies to a retry", 8,
         ("Revision 61     /     Both sentences", old), ("Revision 62     /     Both sentences", new)),
    ]
    for index, (heading, seconds, left, right) in enumerate(cards):
        canvas, draw, label = film.page(font, "Jumpon")
        label(1380, 28, "Opening replay     /     Frame 4     /     0.20 s", 25, 660, film.MUTED, True)
        label(58, 80, heading, 54, 1320)
        control_color = film.MUTED if index == 0 else film.SIDES[1][2]
        label(60, 163, " ".join(evidence["controls"].split()), 29, 1320, control_color)
        draw.line((60, 218, 1380, 218), film.RULE, 2)
        paste(canvas, jpeg, 60, 242)
        for top, key, title in ((250, "score_goal", "Goal"), (453, "retry", "Optional retry after game over")):
            label(740, top, title, 28, 640, film.MUTED)
            lines = [""]
            for word in f'“{evidence[key]}”'.split():
                line = f"{lines[-1]} {word}".strip()
                if film.font(font, 33).getlength(line) > 640:
                    lines.append(word)
                else:
                    lines[-1] = line
            assert len(lines) <= 3
            color = film.SIDES[0][2] if key == "retry" and index == 0 else film.INK
            for offset, line in enumerate(lines):
                label(740, top + 49 + offset * 42, line, 33, 640, color)
        draw.line((60, 665, 1380, 665), film.RULE, 2)
        for (_, x, color), (name, action) in zip(film.SIDES, (left, right), strict=True):
            label(x, 686, name, 28, 640, film.MUTED)
            label(x, 734, request(action), 42, 640, color)
        yield canvas, seconds * film.FPS


def gameplay(film, font, name, game, pair):
    fps = film.FPS
    end = max(4 * fps, *(game[role]["score_frame"] for role, _, _ in film.SIDES))
    opening_end = min(6 * fps, end)
    finish = max(opening_end, end - 2 * fps)
    game["playback"] = dict(rate=0.5, first=4, last=end, first_hold_s=9, last_hold_s=4)
    if finish > opening_end:
        game["playback"].update(cut_after=opening_end - 1, resume_at=finish)
    for tick in list(range(4, opening_end)) + list(range(finish, end + 1)):
        canvas, draw, label = film.page(font, f"Fresh board     /     {name}")
        duration = {4: 9 * fps, end: 4 * fps}.get(tick, 2)
        speed = "Half speed" if duration == 2 else "Paused"
        label(1380, 28, f"{speed}     /     Frame {tick}     /     {tick / fps:.2f} s", 25, 620, film.MUTED, True)
        if tick == 4:
            film.paragraph(font, label, 74, f'“{game["goal"]}”', 36, 117)
            label(60, 193, " ".join(game["controls"].split()), 27, 1320, film.MUTED)
        elif tick == end:
            label(58, 88, "Best confirmed scores in one minute", 50, 1320)
            label(60, 171, "Both players had the same goal, controls and starting board.", 30, 1320, film.MUTED)
        else:
            late = finish > opening_end and tick >= finish
            title = "Later in the same minute" if late else "The opening moves"
            label(58, 88, title, 50, 1320)
            label(60, 171, "Each player can request a Space press or skip every 0.2 seconds.",
                  30, 1320, film.MUTED)
        draw.line((60, 232, 1380, 232), film.RULE, 2)
        draw.line((60, 232, 60 + round(1320 * tick / (60 * fps)), 232), film.MUTED, 4)
        for role, x, color in film.SIDES:
            player = game[role]
            frames, actions = pair[role]
            label(x, 252, f'Revision {player["revision"]}', 34, 640, color)
            paste(canvas, frames[tick], x, 302)
            if tick == end:
                player.update(shown_frame=tick, shown_sha256=sha256(frames[tick]).hexdigest())
                points = player["best_60s"]
                caption = "1 Space request" if player["presses"] == 1 else f'{player["presses"]} Space requests'
                value = "1 point" if points == 1 else f"{points} points"
            else:
                sent = tick - tick % 4
                caption, value = f"At {sent / fps:.2f} s", request(actions[sent])
            label(x, 744, caption, 30, 310, film.MUTED)
            label(x + 640, 738, value, 38, 410, color, True)
        yield canvas, duration


def recap(film, font, games):
    canvas, draw, label = film.page(font, "Six fresh boards")
    label(58, 85, "Space requests and best scores in one minute", 50, 1320)
    columns = (("parent", 735, film.SIDES[0][2]), ("candidate", 1380, film.SIDES[1][2]))
    first = next(iter(games.values()))
    for role, x, color in columns:
        revision = first[role]["revision"]
        label(x, 188, f"Revision {revision}", 34, 400, color, True)
        label(x - 214, 251, "Requests", 27, 170, film.MUTED, True)
        label(x, 251, "Best score", 27, 170, film.MUTED, True)
    for index, (name, game) in enumerate(games.items()):
        top = 317 + 61 * index
        draw.line((60, top - 18, 1380, top - 18), film.RULE, 2)
        label(60, top, name.upper(), 34, 290)
        for role, x, color in columns:
            label(x - 214, top, str(game[role]["presses"]), 34, 170, film.MUTED, True)
            label(x, top, str(game[role]["best_60s"]), 36, 170, color, True)
    draw.line((60, 679, 1380, 679), film.MUTED, 2)
    label(60, 718, "Games with points", 34, 440)
    for role, x, color in columns:
        count = sum(game[role]["best_60s"] > 0 for game in games.values())
        label(x, 718, f"{count} of 6", 36, 200, color, True)
    yield canvas, 10 * film.FPS


def restriction(film, font, root, outcome, result):
    panel = read(root / "held-candidate.json", outcome["held"]["candidate"])
    assert panel["player"] == result["players"]["candidate"]
    failures = [row for row in panel["results"] if not row["launch"] and not row["passed"]]
    case, = failures
    actions = [item["action"] for item in case["failures"]]
    assert len(actions) == len(panel["forms"]) == 6 and all(a == actions[0] for a in actions)
    assert request(actions[0]) == "Space for 100 ms"
    assert outcome["selected"] == "parent" and not outcome["gates"]["negative"]
    result["restriction"] = dict(panel=outcome["held"]["candidate"], prompt=case["id"], action=actions[0])

    canvas, draw, label = film.page(font, "Written instructions")
    label(58, 87, "One time it should have waited", 55, 1320)
    label(60, 183, "A separate test used six control layouts and this same instruction.", 32, 1320, film.MUTED)
    draw.line((60, 246, 1380, 246), film.RULE, 2)
    film.paragraph(font, label, 290, f'“{case["description"]}”', 42, 205)
    draw.line((60, 519, 1380, 519), film.RULE, 2)
    label(60, 558, "Expected on all six", 29, 640, film.MUTED)
    label(740, 558, "Revision 62 on all six", 29, 640, film.MUTED)
    label(60, 614, "Skip", 42, 640, film.SIDES[0][2])
    label(740, 614, request(actions[0]), 42, 640, film.SIDES[1][2])
    label(60, 729, "I kept revision 50.", 34, 1320)
    yield canvas, 15 * film.FPS


def render(bench, root, output):
    helper = bench / "round-entry/scoring-conditions/film.py"
    font = bench.parent / "site/fonts/dm-sans-bold.ttf"
    assert sha256(helper.read_bytes()).hexdigest() == FILM
    assert sha256(font.read_bytes()).hexdigest() == FONT
    film = SimpleNamespace(**run_path(str(helper)))
    reader = film.reader_for(bench)
    raw = (root / "outcome.json").read_bytes()
    outcome = json.loads(raw)
    lock = read(root / "freeze.json", outcome["freeze"])
    evidence, jpeg = replay(film, reader, bench, root, lock)
    result, clips = fresh(film, reader, bench, root, outcome, lock)
    result.update(outcome=sha256(raw).hexdigest(), replay=evidence)
    scenes = [opening(film, font, evidence, jpeg)]
    for name, pair in clips.items():
        scenes.append(gameplay(film, font, name, result["games"][name], pair))
    scenes.append(recap(film, font, result["games"]))
    scenes.append(restriction(film, font, root, outcome, result))
    frames = 0
    with TemporaryDirectory(dir=output.parent) as scratch:
        movie = Path(scratch) / "film.mp4"
        command = [
            "ffmpeg", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
            "-s", f"{film.SIZE[0]}x{film.SIZE[1]}", "-r", str(film.FPS), "-i", "pipe:0",
            "-c:v", "libx264", "-threads", "1", "-crf", "16", "-pix_fmt", "yuv420p",
            "-movflags", "+faststart", str(movie),
        ]
        with subprocess.Popen(command, stdin=subprocess.PIPE) as encoder:
            for scene in scenes:
                for canvas, duration in scene:
                    data = canvas.tobytes()
                    for _ in range(duration):
                        encoder.stdin.write(data)
                    frames += duration
        if encoder.returncode:
            raise subprocess.CalledProcessError(encoder.returncode, command)
        output.hardlink_to(movie)
    return dict(result, sha256=sha256(output.read_bytes()).hexdigest(), bytes=output.stat().st_size,
                frames=frames, fps=film.FPS, size=film.SIZE, seconds=frames / film.FPS)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__, allow_abbrev=False)
    for key in ("benchmarks", "evidence", "output"):
        cli.add_argument(key, type=lambda p: Path(p).resolve())
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Run python -I -B with assertions enabled")
    args = cli.parse_args()
    print(json.dumps(render(args.benchmarks, args.evidence, args.output), indent=2, allow_nan=False))
