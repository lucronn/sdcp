"""Compare recorded decisions and scores under six reworded goals."""
from argparse import ArgumentParser
from functools import cache
from hashlib import sha256
from importlib.util import module_from_spec, spec_from_file_location
from io import BytesIO
import json
from pathlib import Path
import subprocess
import sys
import tarfile
from tempfile import TemporaryDirectory

from PIL import Image, ImageDraw, ImageFont


READER = "05d52e7123999d5d93c8f6c5ff384f307e6c5bc876a27c1774a186fd9c34e6cf"
SOURCE = "34863c75ed54634abdeba76fa3ace1928330e31501071b84342e76dd65be2902"
R50 = "d03f38df19800d5701bbc5cd02c866a086d209c88eee1f52b75441532a774ca9"
FPS, SIZE = 20, (1440, 810)
INK, MUTED, RULE = "#f6f7f6", "#bfccd6", "#43505d"
SIDES = (("parent", 60, "#ffcf91"), ("candidate", 740, "#91e0cc"))


def reader_for(benchmarks):
    path = benchmarks / "round-entry/short-press/film.py"
    assert sha256(path.read_bytes()).hexdigest() == READER
    spec = spec_from_file_location("short_press", path)
    reader = module_from_spec(spec)
    spec.loader.exec_module(reader)
    reader.OPENING = [(frame, 1) for frame in range(4, 1196)]
    return reader


def requests(reader, folder, role, report, registry, frames):
    recorded = report["recorded"]
    logs = {}
    with tarfile.open(folder / f"{role}.tar.xz", "r|xz") as archive:
        for item in archive:
            if item.name in (f"{role}/turns.jsonl", f"{role}/camera-requests.jsonl"):
                name = Path(item.name).name
                logs[name] = reader.checked(archive.extractfile(item).read(), recorded["evidence"][name])
    first = json.loads(logs["camera-requests.jsonl"].splitlines()[0])
    assert first["frame"] == 4
    for key in ("description", "controls"):
        assert first["fields"]["info"][key] == registry[key]
    actions = {}
    for i, line in enumerate(logs["turns.jsonl"].splitlines(), 1):
        turn = json.loads(line)
        tick = turn["frame"]
        assert tick == i * 4 and turn["image_sha256"] == sha256(frames[tick]).hexdigest()
        if i > 1:
            receipt = turn["previous"]
            assert receipt["ok"] and receipt["frame"] == tick
            assert receipt["tool"] == actions[tick - 4][0]
        tool, params = turn["tool"], turn["params"]
        assert tool == "skip" or (tool == "press_key" and params["key"] == "Space")
        actions[tick] = tool, params
    assert len(actions) == 299
    assert sum(tool == "press_key" for tool, _ in actions.values()) == recorded["calls"].get("press_key", 0)
    return actions


def footage(benchmarks, root):
    reader = reader_for(benchmarks)

    def read(path, pin):
        return json.loads(reader.checked(path.read_bytes(), pin))

    raw = (root / "summary.json").read_bytes()
    summary = json.loads(raw)
    plan = read(root / "registration.json", summary["registration"])
    lock = read(root / "freeze.json", summary["freeze"])
    source = read(benchmarks / "round-entry/one-key/registration.json", SOURCE)
    goals = read(root / "challenges.json", lock["challenges"])
    assert plan["freeze"] == summary["freeze"] and lock["source"] == SOURCE
    assert plan["players"] == summary["players"] == lock["players"]
    assert lock["players"]["parent"] == R50 and lock["players"]["candidate"] != R50
    reader.REVISIONS[lock["players"]["candidate"]] = 60
    names = source["names"]
    assert names == lock["games"] == plan["names"] and len(names) == 6
    assert set(names) == plan["games"].keys() == summary["games"].keys()
    gains = []
    for name in names:
        arms = summary["games"][name]["live"]
        if arms["parent"]["points"]["60"] == 0 < arms["candidate"]["points"]["60"]:
            gains.append(name)
    featured = (gains + [name for name in names if name not in gains])[:2]
    clips = {name: {} for name in featured}
    games = {}
    for name, goal in zip(names, goals, strict=True):
        case = plan["games"][name]
        registry = dict(source["games"][name]["registry"], description=goal)
        assert case["game"] == name and case["registry"] == registry
        folder = root / "episodes" / name
        game = dict(seed=case["seed"], goal=goal, controls=registry["controls"])
        for role, _, _ in SIDES:
            arm = summary["games"][name]["live"][role]
            report = read(folder / f"{role}.json", arm["report"])
            assert not arm["invalid"] and arm["archive"] == report["archive"]
            assert report["recorded"]["receipts"] == 298
            player, frames = reader.episode(root, summary, case, role, report, 1196)
            actions = requests(reader, folder, role, report, registry, frames)
            if name in clips:
                clips[name][role] = frames, actions
            # The reader uses the last frame for verification. Only the edit determines what is shown.
            del player["shown_frame"], player["shown_sha256"]
            player["presses"] = report["recorded"]["calls"].get("press_key", 0)
            game[role] = player
        games[name] = game
    return dict(summary=sha256(raw).hexdigest(), registration=summary["registration"],
                freeze=summary["freeze"], players=lock["players"], games=games,
                featured=featured, zero_to_positive=gains), clips


@cache
def font(path, size):
    return ImageFont.truetype(str(path), size)


def page(path, heading):
    canvas = Image.new("RGB", SIZE, "#121d28")
    draw = ImageDraw.Draw(canvas)

    def label(x, y, text, size, width, color=INK, right=False):
        face = font(path, size)
        assert face.getlength(text) <= width, text
        draw.text((x, y), text, font=face, fill=color, anchor="rt" if right else "lt")

    label(60, 28, f"SDCP     /     PRACTICE     /     {heading.upper()}", 25, 760, MUTED)
    return canvas, draw, label


def paragraph(path, label, y, text, preferred, height):
    words = text.split()
    for size in range(preferred, 27, -2):
        lines = [words[0]]
        for word in words[1:]:
            joined = f"{lines[-1]} {word}"
            if font(path, size).getlength(joined) > 1320:
                lines.append(word)
            else:
                lines[-1] = joined
        if len(lines) * (size + 11) <= height:
            break
    else:
        raise ValueError("Text too long for the title card")
    for index, line in enumerate(lines):
        label(60, y + index * (size + 11), line, size, 1320)


def brief(path, name, game):
    canvas, draw, label = page(path, name)
    label(58, 95, "Will SDCP start when the goal changes?", 58, 1320)
    draw.line((60, 195, 1380, 195), RULE, 2)
    label(60, 237, "Goal shown to both revisions", 32, 1320, MUTED)
    paragraph(path, label, 301, f'“{game["goal"]}”', 48, 220)
    label(60, 554, "Controls shown to both revisions", 32, 1320, MUTED)
    control, move = game["controls"].split("\n", 1)
    paragraph(path, label, 615, control, 35, 96)
    label(60, 724, " ".join(move.split()), 35, 1320)
    words = len(game["goal"].split()) + len(game["controls"].split())
    return canvas, max(6, (words + 3) // 4) * FPS


def clip(path, name, game, pair):
    yield brief(path, name, game)
    # Both sides always use the same camera tick, including the cut to the score.
    cuts = [(4, 3 * FPS)] + [(t, 2) for t in range(5, 65)]
    peak = max(game[role]["score_frame"] for role, _, _ in SIDES)
    end = peak if peak > 64 else 1196
    cuts.extend((t, 2) for t in range(max(65, end - FPS), end))
    cuts.append((end, 4 * FPS))
    for tick, duration in cuts:
        canvas, draw, label = page(path, name)
        rate = "Half speed" if duration == 2 else "Paused"
        label(1380, 28, f"{rate}     /     Frame {tick}     /     {tick / FPS:.2f} s", 25, 620, MUTED, True)
        if tick == end:
            title = "Best score in 60 seconds"
            left, right = game["parent"]["presses"], game["candidate"]["presses"]
            if left == 0:
                subtitle = f"Revision 50 made no requests to press Space. Revision 60 made {right}."
            else:
                subtitle = f"Revision 50 asked to press Space {left} times. Revision 60 asked {right} times."
        else:
            title = "First decision" if tick == 4 else "The opening moves"
            if tick > 64:
                title = "Just before the best score" if peak == end else "The last second of play"
            subtitle = "Space starts the game. The labels below show the latest requests."
        label(58, 76, title, 49, 1320)
        label(60, 145, subtitle, 29, 1320, MUTED)
        draw.line((60, 195, 1380, 195), RULE, 2)
        for role, x, color in SIDES:
            player = game[role]
            frames, actions = pair[role]
            label(x, 216, f"Revision {player['revision']}", 35, 640, color)
            with Image.open(BytesIO(frames[tick])) as picture:
                assert picture.size == (640, 400)
                canvas.paste(picture, (x, 274))
            if tick == end:
                points = player["best_60s"]
                descriptor, value = "Best in 60 s", "1 point" if points == 1 else f"{points} points"
                player["shown_frame"] = tick
                player["shown_sha256"] = sha256(frames[tick]).hexdigest()
            else:
                sent = tick - tick % 4
                tool, params = actions[sent]
                descriptor = f"At {sent / FPS:.2f} s"
                value = "No new press" if tool == "skip" else f"Space for {params['hold_ms']} ms"
            label(x, 727, descriptor, 32, 250, MUTED)
            label(x + 640, 719, value, 41, 380, color, True)
        yield canvas, duration


def recap(path, games):
    canvas, draw, label = page(path, "Six games")
    label(58, 79, "Best score in each one-minute run", 53, 1320)
    label(60, 159, "Each pair played from the same starting conditions with the same goal and controls.", 29, 1320, MUTED)
    label(60, 242, "Game", 32, 500, MUTED)
    for role, x, color in SIDES:
        label(x + 640, 242, "Revision 50" if role == "parent" else "Revision 60", 32, 500, color, True)
    for index, (name, game) in enumerate(games.items()):
        y = 310 + index * 62
        draw.line((60, y - 18, 1380, y - 18), RULE, 2)
        label(60, y, name.upper(), 34, 500)
        for role, x, color in SIDES:
            label(x + 640, y, str(game[role]["best_60s"]), 36, 500, color, True)
    draw.line((60, 675, 1380, 675), MUTED, 2)
    label(60, 710, "Games with points", 37, 490)
    for role, x, color in SIDES:
        count = sum(game[role]["best_60s"] > 0 for game in games.values())
        label(x + 640, 710, f"{count} of 6", 37, 320, color, True)
    yield canvas, 8 * FPS


def render(benchmarks, evidence, output):
    result, clips = footage(benchmarks, evidence)
    path = benchmarks.parent / "site/fonts/dm-sans-bold.ttf"
    scenes = [clip(path, name, result["games"][name], clips[name]) for name in result["featured"]]
    scenes.append(recap(path, result["games"]))
    frames = 0
    with TemporaryDirectory(dir=output.parent) as scratch:
        movie = Path(scratch) / "film.mp4"
        command = [
            "ffmpeg", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
            "-s", f"{SIZE[0]}x{SIZE[1]}", "-r", str(FPS), "-i", "pipe:0",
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
                frames=frames, fps=FPS, size=SIZE, seconds=frames / FPS)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for key in ("benchmarks", "evidence", "output"):
        cli.add_argument(key, type=lambda p: Path(p).resolve())
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Run python -I -B with assertions enabled")
    args = cli.parse_args()
    print(json.dumps(render(args.benchmarks, args.evidence, args.output), indent=2, allow_nan=False))
