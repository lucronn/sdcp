"""Report and illustrate a rejected pair without awarding a result for it."""
from argparse import ArgumentParser
from collections import Counter
import json
from pathlib import Path
from runpy import run_path
import subprocess
import sys
from tempfile import TemporaryDirectory

from PIL import Image, ImageDraw


def rejected_pair(judge, lab, plan, name, tools):
    case = plan["cases"][name]
    cards, frames, actions = {}, {}, {}
    for role, pin in plan["books"].items():
        folder = lab / "pairs" / f"{name}-{role}"
        agent = plan["agents"][role]["agent.py"]
        cards[role], frames[role], actions[role] = judge["measure"](folder, case, pin, agent, tools)
    assert cards["trial"]["browser"] == cards["parent"]["browser"]
    assert actions["trial"] == actions["parent"]
    mismatches = []
    for index, (before, after) in enumerate(zip(*frames.values(), strict=True), 1):
        if before != after:
            mismatches.append(dict(frame=index, parent=before, trial=after))
    assert mismatches
    return dict(players=cards, first_difference=None, winner="invalid",
                matched_pictures=mismatches[0]["frame"] - 1, different_pictures=mismatches)


def diagnose(judge, lab, benchmarks, kit, pin):
    # Require the registered grader to reject the actual recording for this reason.
    try:
        judge["compare"](lab, benchmarks, kit, pin)
    except ValueError as error:
        rejection = str(error)
    else:
        raise ValueError("Use the registered grade for a valid comparison")
    plan = judge["read"](lab / "registration.json")
    tools = judge["readers"](benchmarks, kit)
    games = {}
    for name in plan["cases"]:
        if rejection == f"{name}: pictures differ before the first action change":
            games[name] = rejected_pair(judge, lab, plan, name, tools)
        else:
            games[name] = judge["paired"](lab, plan, name, tools)
    wins = Counter(game["winner"] for game in games.values())
    assert wins["invalid"] == 1
    cards = [card for game in games.values() for card in game["players"].values()]
    totals = {field: sum(card[field] for card in cards) for field in ("steps", "pictures", "receipts")}
    progress = {role: [key for key, game in games.items() if game["players"][role]["score"] > 0]
                for role in plan["books"]}
    return dict(registration=pin, rejection=rejection, games=games, totals=totals, progress=progress,
                outcomes={key: wins[key] for key in (*plan["books"], "tie", "invalid")})


def film_report(film, lab, benchmarks, results, output):
    assert results == film["read"](lab / "results.json")
    plan = film["read"](lab / "registration.json")
    controls = film["read"](lab / "controls.json")
    faces = film["fonts"](benchmarks.parent / "site/fonts")
    scenes = [film["introduction"](lab, faces, plan, controls)]
    for name, case in plan["cases"].items():
        proof = controls["observations"][name]
        scenes.append(film["clip"](lab, faces, case, proof, results["games"][name]))
    scenes.append(film["summary"](faces, plan, results))
    key, = [name for name, game in results["games"].items() if game["winner"] == "invalid"]
    first = results["games"][key]["different_pictures"][0]["frame"]
    title = plan["cases"][key]["registry"]["title"]
    label = f"{title} excluded  /  Frame {first} differs"
    assert faces["label"].getlength(label) <= 530
    size = film["SIZE"]
    fps = film["FPS"]
    count = 0
    with TemporaryDirectory(dir=output.parent) as temp:
        movie = Path(temp) / "report.mp4"
        command = ["ffmpeg", "-v", "error", "-nostdin", "-n", "-f", "rawvideo", "-pix_fmt", "rgb24",
                   "-s", f"{size[0]}x{size[1]}", "-r", str(fps), "-i", "pipe:0", "-an", "-c:v", "libx264",
                   "-threads", "2", "-preset", "veryfast", "-crf", "15", "-pix_fmt", "yuv420p",
                   "-movflags", "+faststart", str(movie)]
        with subprocess.Popen(command, stdin=subprocess.PIPE) as encoder:
            for scene in scenes:
                for data, repeat in scene:
                    image = Image.frombytes("RGB", size, data)
                    draw = ImageDraw.Draw(image)
                    draw.text((650, 42), label, fill="#992518", font=faces["label"], anchor="ms")
                    for _ in range(repeat):
                        encoder.stdin.write(image.tobytes())
                    count += repeat
        if encoder.returncode:
            raise RuntimeError("Video encoding failed")
        output.hardlink_to(movie)
    return dict(size=size, fps=fps, frames=count, seconds=count / fps, bytes=output.stat().st_size,
                sha256=film["digest"](output), registration=results["registration"],
                results=film["digest"](lab / "results.json"), exclusion=label)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for key in ("lab", "benchmarks", "kit", "output"):
        cli.add_argument(key, type=lambda p: Path(p).resolve())
    cli.add_argument("--registration", required=True)
    cli.add_argument("--film", action="store_true")
    args = cli.parse_args()
    if not __debug__ or not sys.flags.isolated or not sys.dont_write_bytecode or args.output.exists():
        cli.error("Use python -I -B and a fresh output path")
    grader = run_path(str(args.lab / "grade.py"))
    results = diagnose(grader, args.lab, args.benchmarks, args.kit, args.registration)
    if args.film:
        film = run_path(str(args.lab / "film.py"))
        print(json.dumps(film_report(film, args.lab, args.benchmarks, results, args.output), indent=2))
    else:
        grader["save"](args.output, results)
        print(results["rejection"], results["outcomes"])
