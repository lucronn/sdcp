"""Freeze the public games, the measure of points and two single-tap interventions."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from tempfile import NamedTemporaryFile
import os


FRAMES = (244, 604)
PANELS = {
    "one-key": ("9ee5299063a44e25a61d2ce91606779d6c844bbdea5483739bd3d89f109abbb9",
                "34863c75ed54634abdeba76fa3ace1928330e31501071b84342e76dd65be2902"),
    "score-feedback": ("f154c7ccc338b4a56acb2eb59dc48faaab668c76e836bdcf668b24f62927e05f",
                       "262c0dcb2cf89a89f7e2fab6682d3bfe1257b6bef449c4ed5c8324812cafe4c1"),
}
TIMER = "4513e4701a60cff6b2d5a4b3d95e1e5c3c87a61aa9656c5e595d158a82a72dd6"


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def checked(path, pin):
    data = path.read_bytes()
    if sha256(data).hexdigest() != pin:
        raise ValueError(f"Wrong file digest for {path.name}")
    return json.loads(data)


def book(frame):
    if type(frame) is not int or frame not in FRAMES:
        raise ValueError("Unregistered omission")
    player = f"""%%writefile agent.py
from gga.protocol import Action


class Agent:
    def step(self, obs, tools):
        if obs.frame % 8 == 4 and obs.frame != {frame}:
            return Action("press_key", {{"key": "Space"}})
        return Action("skip", {{}})
"""
    server = ("from kaggle_evaluation.gga.gga_inference_server import GGAInferenceServer\n"
              "GGAInferenceServer().run()\n")
    cells = [dict(cell_type="code", id=name, metadata={}, execution_count=None, outputs=[],
                  source=src.splitlines(True)) for name, src in (("agent", player), ("server", server))]
    return (json.dumps(dict(nbformat=4, nbformat_minor=5, metadata={}, cells=cells), indent=2) + "\n").encode()


def cases(benchmarks):
    found = {}
    for panel, (_, pin) in PANELS.items():
        plan = checked(benchmarks / "round-entry" / panel / "registration.json", pin)
        assert len(plan["names"]) == 6 and set(plan["names"]) == set(plan["games"])
        for name in plan["names"]:
            assert name.isalnum() and name not in found
            item = plan["games"][name]
            assert item["game"] == name and item["seconds"] == 60 and item["viewport"] == [640, 400]
            assert item["registry"]["published"] is False
            found[name] = panel, item
    return found


def case(benchmarks, name):
    return cases(benchmarks)[name][1]


def panel_name(benchmarks, name):
    return cases(benchmarks)[name][0]


def registration(benchmarks):
    games = {}
    panels = {}
    for name, (panel, item) in cases(benchmarks).items():
        folder = benchmarks / "round-entry" / panel
        if panel not in panels:
            panels[panel] = checked(folder / "summary.json", PANELS[panel][0])
        summary = panels[panel]
        pin = summary["games"][name]["result"]
        result = checked(folder / "games" / name / "result.json", pin)
        assert result["game"] == name and result["registration"] == summary["registration"] == PANELS[panel][1]
        original = result["players"]["periodic"]
        assert original["notebook"] == TIMER and original["seed"] == item["seed"]
        assert original["calls"] == {"skip": 149, "press_key": 150}
        games[name] = dict(panel=panel, seed=item["seed"], source=item["source"], result=pin,
                           archive=result["archive"]["sha256"], requests=original["ordered_requests"])
    return dict(version=1, names=list(games), games=games, frames=list(FRAMES), fps=20, grid_frames=4,
                baseline=TIMER, books={str(f): sha256(book(f)).hexdigest() for f in FRAMES},
                schedule="100 ms Space tap at f % 8 == 4, otherwise skip. Omit only the registered tap.",
                horizons_seconds=[5, 10], primary="best confirmed score or high through f+204, compared with f+4",
                secondary="peak current score confirmed wholly within each post-delivery window",
                confirmation="two equal readings on consecutive images of the same counter",
                targets=dict(different=6, games=4, both_actions=True),
                study=digest(Path(__file__)),
                panels={k: dict(summary=v[0], registration=v[1]) for k, v in PANELS.items()})


def check_tapes(benchmarks):
    from runpy import run_path
    from types import SimpleNamespace
    from gga.protocol import Action

    # Execute the exact registered notebooks against the public protocol.
    panel = run_path(str(benchmarks / "round-entry/one-key/panel.py"))
    baseline = panel["control_book"]("periodic")
    assert sha256(baseline).hexdigest() == TIMER

    def actions(data):
        program = "".join(json.loads(data)["cells"][0]["source"])
        header, source = program.split("\n", 1)
        assert header == "%%writefile agent.py"
        scope = {}
        exec(compile(source, "agent.py", "exec"), scope)
        agent = scope["Agent"]()
        schedule = []
        for frame in range(4, 1200, 4):
            move = agent.step(SimpleNamespace(frame=frame), [])
            assert isinstance(move, Action)
            schedule.append((move.tool, move.params))
        return schedule

    reference = actions(baseline)
    for frame in FRAMES:
        alt = actions(book(frame))
        changed = [4*i for i, (a, b) in enumerate(zip(reference, alt, strict=True), 1) if a != b]
        assert changed == [frame]
        i = frame//4-1
        assert reference[i] == ("press_key", {"key": "Space"}) and alt[i] == ("skip", {})
    for invalid in (4, 245, 604.0, None):
        try:
            book(invalid)
        except ValueError:
            continue
        raise AssertionError("Unregistered frame accepted")
    print("Verified both 299-command schedules and four invalid frame cases")


if __name__ == "__main__":
    if not (__debug__ and __import__("sys").flags.isolated):
        raise RuntimeError("Use python -I -B with assertions")
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("benchmarks", type=lambda p: Path(p).resolve())
    cli.add_argument("kit", type=lambda p: Path(p).resolve())
    cli.add_argument("output", type=Path)
    args = cli.parse_args()
    import sys
    sys.path.insert(0, str(args.kit))
    check_tapes(args.benchmarks)
    data = (json.dumps(registration(args.benchmarks), indent=2) + "\n").encode()
    target = args.output.resolve()
    target.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(dir=target.parent) as file:
        file.write(data)
        file.flush()
        try:
            os.link(file.name, target)
        except FileExistsError:
            pass
    assert target.read_bytes() == data
    print(sha256(data).hexdigest(), target.name)
