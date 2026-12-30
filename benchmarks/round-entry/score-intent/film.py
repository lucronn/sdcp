"""Show the DESCENTS timing replay, then a fresh pair of one-minute games."""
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
SOURCE = "b517c2f7205e19368ec53dd7a11083cd6c6e23508e8719fa7dbec139e6ad0bfb"
FONT = "2a8e7f713ee79fbccdef3cef5c787aff47580299f7da60144961e7db2ec08211"


def read(path, pin):
    data = path.read_bytes()
    assert sha256(data).hexdigest() == pin, path
    return json.loads(data)


def replay(film, bench, root, lock):
    prior = bench / "round-entry/scoring-conditions"
    outcome = read(prior / "outcome.json", SOURCE)
    summary = read(prior / "summary.json", outcome["summary"])
    plan = read(prior / "registration.json", summary["registration"])
    canonical = read(prior / "canonical.json", outcome["canonical"])
    original = read(bench / "round-entry/one-key/registration.json", film.SOURCE)
    case = plan["games"]["descents"]
    registry = original["games"]["descents"]["registry"]
    assert registry["controls"] == case["registry"]["controls"]
    pins = lock["reports"]
    old = read(root / "old.json", pins["old.json"])
    new = read(root / "repaired.json", pins["repaired.json"])
    assert old["player"] == summary["players"]["candidate"] == canonical["player"]
    assert new["player"] == lock["players"]["candidate"] != old["player"]
    assert old["source"] == new["source"] == SOURCE
    assert old["games"].keys() == new["games"].keys() == canonical["games"].keys()
    assert old["recorded"] == 1794 and old["matched"] == outcome["matches"]
    for name, reference in canonical["games"].items():
        assert all(old["games"][name][key] == value for key, value in reference.items())
    for report in (old, new):
        assert sum(row["matched"] for row in report["games"].values()) == report["matched"]
        for row in report["games"].values():
            assert (row["matched"] == 299) == (row["neutral"] == row["timed"])

    reader = film.reader_for(bench)
    reader.REVISIONS[old["player"]] = 60
    folder = prior / "episodes/descents"
    digest = summary["games"]["descents"]["live"]["candidate"]["report"]
    recording = read(folder / "candidate.json", digest)
    _, pictures = reader.episode(prior, summary, case, "candidate", recording, 1196)
    actions = film.requests(reader, folder, "candidate", recording, case["registry"], pictures)
    recorded = json.dumps(list(actions.values()), sort_keys=True, separators=(",", ":"))
    first = old["games"]["descents"]
    assert first["timed"] == sha256(recorded.encode()).hexdigest()
    assert first["first_difference"] == 12 and first["first"] == first["frame12"]
    assert first["first"]["timed"] == list(actions[12])
    comparisons = {}
    for revision, filename, report in ((60, "old.json", old), (61, "repaired.json", new)):
        row = report["games"]["descents"]
        comparisons[str(revision)] = dict(
            report=pins[filename], player=report["player"], requests=row["frame12"],
            neutral=row["neutral"], timed=row["timed"], first_difference=row["first_difference"],
            descents=row["matched"], matched=report["matched"],
        )
    return dict(source=SOURCE, camera=digest, frame=12, jpeg=sha256(pictures[12]).hexdigest(),
                neutral=registry["description"], timed=case["registry"]["description"],
                controls=registry["controls"], revisions=comparisons), pictures[12]


def paste(canvas, jpeg, x, y):
    with Image.open(BytesIO(jpeg)) as picture:
        assert picture.size == (640, 400)
        canvas.paste(picture, (x, y))


def comparison(film, font, evidence, jpeg):
    # Use the same scale for the requested durations on both cards.
    longest = max(params.get("hold_ms", 0) for row in evidence["revisions"].values()
                  for _, params in row["requests"].values())
    for revision, row in evidence["revisions"].items():
        canvas, draw, label = film.page(font, "Descents")
        label(1380, 28, "Replay     /     Frame 12     /     0.60 s", 25, 620, film.MUTED, True)
        if revision == "60":
            title = "Revision 60 missed the high-score question"
            detail = "Only the first wording turned on score tracking. The question led to a longer request."
        else:
            requests = row["requests"]
            title = "Revision 61 still gave different replies"
            if requests["neutral"] == requests["timed"]:
                hold = requests["neutral"][1].get("hold_ms")
                action = f"requested {hold:,} ms" if hold else "skipped"
                title = f"Revision 61 {action} for both goals"
            detail = "Revision 61 checks whether a higher score helps before choosing how long to hold Space."
        label(58, 81, title, 49, 1320)
        label(60, 154, "Hold Space to thrust up. Both replays used the same pictures and earlier inputs.",
              29, 1320, film.MUTED)
        draw.line((60, 208, 1380, 208), film.RULE, 2)
        paste(canvas, jpeg, 60, 233)
        for key, top, color in (("neutral", 235, film.SIDES[0][2]), ("timed", 446, film.SIDES[1][2])):
            lines = [""]
            for word in f'“{evidence[key]}”'.split():
                line = f"{lines[-1]} {word}".strip()
                if film.font(font, 31).getlength(line) > 640:
                    lines.append(word)
                else:
                    lines[-1] = line
            assert len(lines) <= 3
            for index, line in enumerate(lines):
                label(740, top + 39 * index, line, 31, 640)
            tool, params = row["requests"][key]
            assert tool == "skip" or (tool == "press_key" and params["key"] == "Space")
            hold = params.get("hold_ms", 0)
            label(740, top + 129, f"{hold:,} ms" if hold else "Skip", 42, 205, color)
            draw.line((970, top + 147, 1380, top + 147), film.RULE, 15)
            if hold:
                draw.line((970, top + 147, 970 + round(410 * hold / longest), top + 147), color, 15)
        draw.line((60, 659, 1380, 659), film.RULE, 2)
        label(60, 683, detail, 29, 1320)
        counts = (f'Matching replies     /     DESCENTS   {row["descents"]} of 299'
                  f'     /     All six games   {row["matched"]:,} of 1,794')
        label(60, 744, counts, 30, 1320, film.MUTED)
        yield canvas, (12 if revision == "60" else 8) * film.FPS


def gameplay(film, font, name, game, pair):
    fps = film.FPS
    peak = max(game[role]["score_frame"] for role, _, _ in film.SIDES)
    end = max(4 * fps, peak)
    # Keep the opening continuous on both sides. Cut to the final two seconds before a late peak.
    opening = min(6 * fps, end)
    finish = max(opening, end - 2 * fps)
    game["playback"] = dict(rate=0.5, first=4, last=end, first_hold_s=9, last_hold_s=4)
    if finish > opening:
        game["playback"].update(cut_after=opening - 1, resume_at=finish)
    ticks = list(range(4, opening)) + list(range(finish, end + 1))
    assert pair["parent"][0][4] == pair["candidate"][0][4]
    for tick in ticks:
        canvas, draw, label = film.page(font, f"Fresh board     /     {name}")
        paused = tick in (4, end)
        speed = "Paused" if paused else "Half speed"
        label(1380, 28, f"{speed}     /     Frame {tick}     /     {tick / fps:.2f} s", 25, 620, film.MUTED, True)
        if tick == 4:
            film.paragraph(font, label, 79, f'“{game["goal"]}”', 36, 97)
            label(60, 189, " ".join(game["controls"].split()), 27, 1320, film.MUTED)
        elif tick == end:
            label(58, 88, "Best confirmed scores in one minute", 50, 1320)
            left, right = game["parent"]["presses"], game["candidate"]["presses"]
            label(60, 171, f"Requests to press Space     /     Revision 50   {left}     /     Revision 61   {right}",
                  30, 1320, film.MUTED)
        else:
            label(58, 88, "Two players on the same starting board", 50, 1320)
            label(60, 171, "Each side shows the latest request. A later request can change the hold.",
                  30, 1320, film.MUTED)
        draw.line((60, 236, 1380, 236), film.RULE, 2)
        for role, x, color in film.SIDES:
            player = game[role]
            frames, actions = pair[role]
            label(x, 252, f'Revision {player["revision"]}', 34, 640, color)
            paste(canvas, frames[tick], x, 302)
            if tick == end:
                player.update(shown_frame=tick, shown_sha256=sha256(frames[tick]).hexdigest())
                points = player["best_60s"]
                caption, value = "Best in 60 s", "1 point" if points == 1 else f"{points} points"
            else:
                sent = tick - tick % 4
                tool, params = actions[sent]
                caption = f"At {sent / fps:.2f} s"
                value = "No new press" if tool == "skip" else f'Space for {params["hold_ms"]:,} ms'
            label(x, 744, caption, 30, 230, film.MUTED)
            label(x + 640, 738, value, 38, 410, color, True)
        duration = {4: 9 * fps, end: 4 * fps}.get(tick, 2)
        yield canvas, duration


def recap(film, font, games):
    canvas, draw, label = film.page(font, "Six fresh boards")
    label(58, 84, "Best confirmed scores in paired play", 53, 1320)
    label(60, 167, "Both players got the same goal, controls and starting board in each game.", 30, 1320, film.MUTED)
    for role, x, color in film.SIDES:
        revision = 50 if role == "parent" else 61
        label(x + 640, 243, f"Revision {revision}", 34, 500, color, True)
    for index, (name, game) in enumerate(games.items()):
        top = 320 + 61 * index
        draw.line((60, top - 18, 1380, top - 18), film.RULE, 2)
        label(60, top, name.upper(), 34, 420)
        for role, x, color in film.SIDES:
            label(x + 640, top, str(game[role]["best_60s"]), 36, 400, color, True)
    draw.line((60, 681, 1380, 681), film.MUTED, 2)
    label(60, 718, "Games with points in 60 s", 34, 470)
    for role, x, color in film.SIDES:
        count = sum(game[role]["best_60s"] > 0 for game in games.values())
        label(x + 640, 718, f"{count} of 6", 36, 300, color, True)
    yield canvas, 9 * film.FPS


def render(bench, root, output):
    helper = bench / "round-entry/scoring-conditions/film.py"
    font = bench.parent / "site/fonts/dm-sans-bold.ttf"
    assert sha256(helper.read_bytes()).hexdigest() == FILM
    assert sha256(font.read_bytes()).hexdigest() == FONT
    film = SimpleNamespace(**run_path(str(helper)))
    raw = (root / "outcome.json").read_bytes()
    outcome = json.loads(raw)
    lock = read(root / "freeze.json", outcome["freeze"])
    evidence, jpeg = replay(film, bench, root, lock)
    result, clips = film.footage(bench, root)
    assert result["summary"] == outcome["summary"] and result["freeze"] == outcome["freeze"]
    # The pinned reader labels its candidate 60. The new recordings use the frozen revision 61.
    for game in result["games"].values():
        game["candidate"]["revision"] = 61
    # With no recovered games, follow the same thruster from the timing check
    # onto its new board. The recap still shows the results of every pair.
    name = result["zero_to_positive"][0] if result["zero_to_positive"] else "descents"
    if name not in clips:
        summary = read(root / "summary.json", outcome["summary"])
        plan = read(root / "registration.json", summary["registration"])
        reader = film.reader_for(bench)
        reader.REVISIONS[lock["players"]["candidate"]] = 61
        case = plan["games"][name]
        folder = root / "episodes" / name
        clips = {name: {}}
        for role, _, _ in film.SIDES:
            arm = summary["games"][name]["live"][role]
            report = read(folder / f"{role}.json", arm["report"])
            _, frames = reader.episode(root, summary, case, role, report, 1196)
            actions = film.requests(reader, folder, role, report, case["registry"], frames)
            clips[name][role] = frames, actions
    result.update(featured=[name], outcome=sha256(raw).hexdigest(), replay=evidence)
    scenes = (comparison(film, font, evidence, jpeg),
              gameplay(film, font, name, result["games"][name], clips[name]),
              recap(film, font, result["games"]))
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
