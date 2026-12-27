"""Verify an installed bar-redraw copy on the block and full maze recordings."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from types import SimpleNamespace

from build_player import BENCH, HERE, digest, read

MAZES = BENCH / "maze-reserves/common-step"
ARCHIVED = ("first-shift", "cleared-entry", "landing-frame", "delayed-drop", "bar-redraw")


def historical_games(folder):
    report = read(folder / "results.json")
    boards = report["games" if folder.name == "first-shift" else "boards"]
    protocol = read(folder / "protocol.json")
    assert report["passed"] and boards.keys() == protocol["boards"].keys()
    pin = dict(read(folder / "package.json"), falling_blocks=protocol["modules"]["trial"])
    for case, pair in boards.items():
        game = pair["trial"]
        assert game["delivery"] and not game["failures"] and game["receipts"] == 898
        assert game["replies"] == 899 and not game["missing_frames"] and not game["invalid_receipts"]
        assert game["notebook"] == pin["notebook"] and game["source"] == pin["agent"]
        assert game["falling_blocks"] == pin["falling_blocks"]
        path = folder / f"{case}-trial.tar.xz"
        assert digest(path) == game["archive_sha256"], path
        yield case, path, pin


def fresh_games():
    folder = HERE / "comparison"
    protocol = read(folder / "protocol.json")
    receipts = read(folder / "run.json")["artifacts"]
    assert receipts.keys() == protocol["boards"].keys() == {f"a{c}" for c in "defghijk"}
    assert protocol["trial"] == HERE.name
    assert protocol["modules"]["trial"] == read(HERE / "protocol.json")["modules"]["trial"]
    pin = dict(read(HERE / "package.json"), falling_blocks=protocol["modules"]["trial"])
    for case in protocol["boards"]:
        path = folder / f"{case}-trial.tar.xz"
        assert digest(path) == receipts[case]["files"][path.name], path
        yield case, path, pin


def alternate_layout(agent):
    from nested import CAMERAS, Episode

    notebook = read(CAMERAS / "notebooks.json")["revised"]
    report = {}
    for case in "acd":
        folder = CAMERAS / f"{case}-revised"
        game = Episode(folder, notebook, seconds=60)
        player = agent.Agent()
        actions = []
        for turn, packet in zip(game.rows, game.packets, strict=True):
            obs = SimpleNamespace(
                frame=turn["frame"], elapsed_s=packet["seconds"], info=game.packets[0]["info"],
                held=packet["held"], last_action=turn["previous"], image=game.images[packet["image"]],
                frames=[(t, game.images[key]) for t, key in packet["recent"]],
            )
            reply = player.step(obs, [])
            assert (reply.tool, reply.params) == (turn["tool"], turn["params"]), (case, obs.frame)
            actions.append((reply.tool, reply.params))
        assert player.unfamiliar.blocks.on_nested_grid and len(actions) == 299 and not game.missing
        stream = json.dumps(actions, sort_keys=True).encode()
        report[case] = dict(archive=digest(folder / "game.tar.xz"), identical=len(actions),
                            original_matches=len(actions), commands=sha256(stream).hexdigest())
    assert report == read(HERE / "controls/nested.json")
    return report


def check_blocks(book, reader, kit, participant, scope):
    from replay_games import replay, verify_modules

    package = read(HERE / "package.json")
    module = read(HERE / "protocol.json")["modules"]["trial"]
    sys.path[:0] = [str(participant), str(reader), str(kit)]
    modules = verify_modules(participant, book.read_bytes(), package, module)
    expected = read(HERE.parent / "cleared-entry/controls.json")["installed"]["modules"]
    expected["falling_blocks.py"] = module
    assert modules == expected and len(package["native_helpers"]) == 7

    import agent
    import falling_blocks
    import growing_trail

    for loaded in (agent, falling_blocks, growing_trail):
        assert Path(loaded.__file__).resolve().parent == participant
    blocks, nested = {}, {}
    if scope != "fresh":
        for name in ARCHIVED:
            games = {}
            for case, path, pin in historical_games(HERE.parent / name):
                games[case] = replay(path, agent.Agent(), pin, historical=name != HERE.name)
            blocks[name] = games
        assert sum(map(len, blocks.values())) == 30
        # Only the last two campaigns have frozen replies from this exact candidate.
        for name, series in (("delayed-drop", "old"), ("bar-redraw", "live")):
            reference = read(HERE / "controls" / f"{series}-trial.json")
            assert reference["notebook"] == package["notebook"] and reference["modules"] == len(modules)
            assert blocks[name] == reference["games"], name
        nested = alternate_layout(agent)
    if scope != "historical":
        blocks["comparison"] = {
            case: replay(path, agent.Agent(), pin, historical=False)
            for case, path, pin in fresh_games()
        }
    return dict(modules=modules, blocks=blocks, nested=nested)


def check_mazes(participant, kit, cache):
    sys.path.insert(0, str(MAZES))
    from check_steps import observe, verify_event
    from fresh import load_case, replay_camera

    plan = read(MAZES / "series.json")
    index = read(MAZES / "series-archives.json")
    expected = read(MAZES / "results.json")["boards"]
    package = read(HERE / "package.json")
    cache.mkdir(parents=True, exist_ok=True)
    mazes = {}
    for case in plan["days"]:
        rows, _, card, _, camera = load_case(case, "trial", plan, index, cache, study=MAZES)
        assert card == expected[case]["trial"]
        trace = replay_camera(participant, kit, cache, camera, index, rows, package, monitor=observe)
        assert Path(sys.modules["agent"].__file__).resolve().parent == participant
        assert trace["first_change"] is None and trace["matched"] == card["replies"] == 1199
        steps = [verify_event(rows, event) for event in trace["decisions"]]
        assert json.loads(json.dumps(steps)) == expected[case]["steps"]
        mazes[case] = dict(replies=trace["matched"], confirmed=sum(s["confirmed"] for s in steps),
                           forks=sum(s["route"]["tied_cases"] > 0 for s in steps),
                           camera=trace["camera_sha256"])
    assert mazes == read(HERE / "controls/mazes.json") == read(MAZES / "controls.json")["installed"]["mazes"]
    return mazes


def verify(book, reader, kit, cache, participant, scope):
    identity = digest(book)
    assert read(participant / "listening.json")["notebook_sha256"] == identity
    # The block and maze readers import different modules named replay.
    command = [sys.executable, "-B", __file__, book, reader, kit, cache, "--participant", participant, "--blocks"]
    if scope:
        command.append(f"--{scope}")
    checked = json.loads(subprocess.check_output(command))
    mazes = {} if scope == "fresh" else check_mazes(participant, kit, cache)
    return dict(notebook=identity, **checked, mazes=mazes)


def run(book, reader, kit, cache, participant=None, scope=None):
    files = read(BENCH / "submission-output/public-roster/hosted-linux/inputs.json")["files"]
    assert len(files) == 102 and all(digest(kit / name) == pin for name, pin in files.items())
    if participant:
        return verify(book, reader, kit, cache, participant, scope)

    sys.path[:0] = [str(kit), str(reader), str(BENCH / "unfamiliar-paddle")]
    from camera_replay import participant as launch

    with TemporaryDirectory() as temp:
        folder = Path(temp).resolve() / "notebook"
        with launch(reader, kit, book, folder) as (_, identity):
            assert identity == digest(book)
        return verify(book, reader, kit, cache, folder, scope)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("book", "reader", "kit", "cache"):
        cli.add_argument(name, type=lambda path: Path(path).resolve())
    cli.add_argument("--participant", type=lambda path: Path(path).resolve(),
                     help="Use the installed notebook left by a starter run")
    cli.add_argument("--blocks", action="store_true", help="Run the block verification subprocess only")
    scope = cli.add_mutually_exclusive_group()
    scope.add_argument("--historical", dest="scope", action="store_const", const="historical")
    scope.add_argument("--fresh", dest="scope", action="store_const", const="fresh")
    if not __debug__:
        cli.error("Enable assertions to verify the notebook")
    args = cli.parse_args()
    if args.blocks:
        if args.participant is None:
            cli.error("--blocks requires --participant")
        result = check_blocks(args.book, args.reader, args.kit, args.participant, args.scope)
    else:
        result = run(args.book, args.reader, args.kit, args.cache, args.participant, args.scope)
    print(json.dumps(result, indent=2, allow_nan=False))
