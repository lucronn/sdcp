"""Cross each Space launch screen with each brief in its own family, one decision only."""
from argparse import ArgumentParser
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import sys
import tarfile


def digest(raw):
    return sha256(raw).hexdigest()


def opening(folder, game):
    plan = (folder / "registration.json").read_bytes()
    results = json.loads((folder / "results.json").read_bytes())
    assert results["registration"] == digest(plan)
    control = json.loads(plan)["cases"][game]["proof"][0]
    assert control == [4, "press_key", {"key": "Space", "hold_ms": 100}]
    card = results["games"][game]["players"]["trial"]
    prefix = "pairs/" + game + "-trial/"
    files = {}
    with tarfile.open(folder / "cameras" / (game + ".tar.xz"), "r|xz") as archive:
        for member in archive:
            if member.isfile() and member.name.startswith(prefix):
                name = member.name[len(prefix):]
                files[name] = archive.extractfile(member).read()
    for name in ("pictures.json", "turns.jsonl", "camera-requests.jsonl"):
        assert digest(files[name]) == card["evidence"][name]
    pic = json.loads(files["pictures.json"])[0]
    request = json.loads(files["camera-requests.jsonl"].splitlines()[0])
    turn = json.loads(files["turns.jsonl"].splitlines()[0])
    assert pic["frame"] == turn["frame"] == request["frame"] == 4 and not request["history"]
    frames = []
    for seconds, key in pic["recent"]:
        jpeg = files["pictures/" + key + ".jpg"]
        assert digest(jpeg) == key
        frames.append((seconds, jpeg))
    assert digest(frames[-1][1]) == pic["image"] == turn["image_sha256"]
    return Observation(frame=4, elapsed_s=pic["seconds"], image=frames[-1][1], frames=frames,
                       held=pic["held"], **request["fields"])


def matrix(root, rounds, game):
    starts = [opening(root / tag / "fresh", game) for tag in rounds]
    rows = []
    for screen in starts:
        responses = []
        for text in starts:
            obs = deepcopy(screen)
            obs.info.update(controls=text.info["controls"], description=text.info["description"])
            action = agent.Agent().step(obs, tools(obs.info["width"], obs.info["height"]))
            if action.tool == "skip":
                responses.append(0)
            elif action.tool == "press_key" and action.params.get("key") == "Space":
                responses.append(1)
            else:
                raise ValueError((action.tool, action.params))
        rows.append(responses)
    return dict(space_by_screen=rows, starts=sum(map(sum, rows)),
                original=sum(row[i] for i, row in enumerate(rows)),
                newest_screen=sum(rows[-1][:-1]), newest_brief=sum(row[-1] for row in rows[:-1]))


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("modules", "kit"):
        cli.add_argument(name, type=lambda value: Path(value).resolve())
    args = cli.parse_args()
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Use python -I -B with assertions enabled")
    sys.path[:0] = [str(args.modules), str(args.kit)]
    import agent
    from gga.protocol import Observation, tools

    here = Path(__file__).resolve().parent
    build = json.loads((args.modules.parent / "build.json").read_bytes())
    for name, pin in build["files"].items():
        assert digest((args.modules / name).read_bytes()) == pin
    rounds = (*run_path(str(here / "transfer.py"))["ROUNDS"], "contrast")
    assert len(rounds) == 16
    report = {game: matrix(here.parent, rounds, game) for game in ("runner", "drag")}
    print(json.dumps(dict(notebook=build["notebook"], order=rounds, **report), indent=2))
