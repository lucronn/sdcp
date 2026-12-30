"""Post-run diagnostic. Change one sentence at a time in the original first request."""
from argparse import ArgumentParser
from contextlib import closing
from functools import partial
from pathlib import Path
from runpy import run_path
from tempfile import TemporaryDirectory
import json
import sys


HERE = Path(__file__).resolve().parent
language = run_path(str(HERE.parent / "round-instructions/language.py"))
read, digest, require = (language[key] for key in ("read", "digest", "require"))


def first_turn(benchmarks, name, case, summary):
    from evidence import Recordings
    from kaggle_evaluation.core.relay import Client

    folder = HERE / "episodes/games" / name
    archive = folder / "pictures.tar.xz"
    require(digest(archive) == summary["archive"]["sha256"], "Changed recording")
    camera = run_path(str(benchmarks / "unfamiliar-paddle/camera_replay.py"))["camera_turns"]
    with TemporaryDirectory() as tmp:
        dest = Path(tmp) / "camera"
        count = Recordings(benchmarks).restore(archive, case["order"], dest)
        require(count == summary["archive"]["pictures"], "Incomplete recording")
        steps = summary["live"]["candidate"]["steps"]
        with closing(camera(dest / "candidate", steps, partial(Client.serialize_request, None))) as turns:
            turn, context, data, tools, _ = next(turns)
    require(turn["frame"] == 4 and not data["last_action"] and not data["program"], "Wrong first turn")
    require(data["info"]["controls"] == case["registry"]["controls"], "Changed instructions")
    return turn, context["wire_sha256"], data, tools


def diagnose(benchmarks, kit, build):
    plan = read(HERE / "registration.json")
    summary = read(HERE / "episodes/summary.json")
    require(summary["registration"] == digest(HERE / "registration.json")
            and plan["freeze"] == digest(HERE / "freeze.json"), "Changed registration")
    player = read(HERE / "freeze.json")["players"]["candidate"]
    notebook, modules = build / "sdcp-contest.ipynb", build / "modules"
    verify = run_path(str(HERE.parent / "late-road-reply/test_late.py"))["check_install"]
    require(digest(notebook) == summary["players"]["candidate"] == player["notebook"]
            and verify(notebook, modules) == player["modules"], "Changed candidate")
    sys.path[:0] = [str(modules), str(kit), str(benchmarks / "round-entry/one-key")]
    import agent
    from gga import protocol

    require(Path(agent.__file__).resolve() == modules / "agent.py", "Unexpected player")
    report = {}
    for name in plan["names"]:
        case = plan["games"][name]
        turn, request, data, catalog = first_turn(benchmarks, name, case, summary["games"][name])
        tools = [protocol.ToolSpec(**item) for item in catalog]
        heading, legend = data["info"]["controls"].split("\n", 1)
        prefix = language["PREFIX"]
        require(heading.startswith(prefix), "Missing sole key declaration")
        start, retry = heading[len(prefix):].split(". ")
        known_start = "Tap Space to begin your first run."
        known_retry = "If you lose, tap Space again to start over."
        variants = {
            "recorded": heading[len(prefix):],
            "change_start": known_start + " " + retry,
            "change_retry": start + ". " + known_retry,
            "change_both": known_start + " " + known_retry,
            "usual": language["ORIGINAL"],
        }
        require(prefix + variants["usual"] + "\n" + legend == case["usual_controls"], "Changed legend")
        rows = {}
        for label, text in variants.items():
            result = language["inspect"](agent, protocol, data, tools, text, legend)
            rows[label] = dict(text=text, action=result["action"], timed=result["timing"] is not None)
        require(rows["recorded"]["action"] == [turn["tool"], turn["params"]], "Different recorded reply")
        report[name] = dict(original_request=request, frame=turn["frame"], variants=rows)
    return dict(notebook=player["notebook"], registration=summary["registration"], games=report)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for argument in ("benchmarks", "kit", "build"):
        cli.add_argument(argument, type=lambda value: Path(value).resolve())
    args = cli.parse_args()
    print(json.dumps(diagnose(args.benchmarks, args.kit, args.build), indent=2))
