"""Run the full installed agent on the four falling boards and the four new maze recordings."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
BENCH = HERE.parents[1]
BLOCKS = BENCH / "falling-blocks/first-shift"


def check_blocks(book, participant, reader, kit):
    sys.path.insert(0, str(BLOCKS))
    from verify_player import read, replay_boards, verify_modules

    sys.path[:0] = [str(participant), str(reader), str(kit)]
    package = read(HERE / "package.json")
    protocol = read(BLOCKS / "protocol.json")
    files = verify_modules(participant, book.read_bytes(), package, protocol["modules"]["trial"])
    blocks = replay_boards(participant, protocol)
    assert blocks == read(BLOCKS / "delivery.json")["boards"]
    return dict(blocks=blocks, files=files)


def verify(book, participant, reader, kit, cache):
    from check_steps import observe, read, verify_event
    from fresh import load_case, replay_role

    package = read(HERE / "package.json")
    identity = sha256(book.read_bytes()).hexdigest()
    assert read(participant / "listening.json")["notebook_sha256"] == identity
    # The two historical game checkers import different modules named replay.
    command = [sys.executable, "-B", __file__, book, reader, kit, cache, "--participant", participant, "--blocks"]
    checked = json.loads(subprocess.check_output(command))
    plan = read(HERE / "series.json")
    index = read(HERE / "series-archives.json")
    original = read(HERE / "results.json")
    assert original["advance"] and all(original["checks"].values())
    cache.mkdir(exist_ok=True, parents=True)
    traces = replay_role("trial", participant, kit, cache, plan, index, HERE, observe)
    assert traces.keys() == plan["days"].keys() == original["boards"].keys()
    mazes = {}
    for case, trace in traces.items():
        rows, _, card, _, camera = load_case(case, "trial", plan, index, cache, study=HERE)
        board = original["boards"][case]
        assert board["trial"] == card and card["notebook"] == package["notebook"]
        assert trace["first_change"] is None and trace["matched"] == card["replies"] == 1199
        assert index["files"][camera]["sha256"] == trace["camera_sha256"]
        steps = [verify_event(rows, event) for event in trace["decisions"]]
        assert json.loads(json.dumps(steps)) == board["steps"]
        assert len(steps) == board["confirmed"]
        mazes[case] = dict(replies=trace["matched"], confirmed=len(steps),
                            forks=board["tied"], camera=trace["camera_sha256"])
    assert sum(board["confirmed"] for board in mazes.values()) == 133
    assert sum(board["forks"] for board in mazes.values()) == 88
    return dict(notebook=identity, modules=checked["files"], blocks=checked["blocks"], mazes=mazes)


def run(book, reader, kit, cache, participant=None):
    if participant:
        return verify(book, participant, reader, kit, cache)
    sys.path[:0] = [str(kit), str(reader), str(BENCH / "unfamiliar-paddle")]
    from camera_replay import participant as launch

    with TemporaryDirectory() as temp:
        installed = Path(temp) / "notebook"
        with launch(reader, kit, book, installed) as (_, identity):
            assert identity == sha256(book.read_bytes()).hexdigest()
        return verify(book, installed, reader, kit, cache)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    for name in ("book", "reader", "kit", "cache"):
        parser.add_argument(name, type=lambda path: Path(path).resolve())
    parser.add_argument("--participant", type=lambda path: Path(path).resolve(),
                        help="Use the actual participant left by a live starter run")
    parser.add_argument("--blocks", action="store_true", help="Run only the falling-block replay")
    if not __debug__:
        parser.error("Enable assertions to verify the replay")
    args = vars(parser.parse_args())
    if args.pop("blocks"):
        args.pop("cache")
        report = check_blocks(**args)
    else:
        report = run(**args)
    print(json.dumps(report, indent=2))
