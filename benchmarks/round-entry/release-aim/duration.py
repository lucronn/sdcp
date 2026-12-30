"""Repeat or regrade the ten-minute follow-up to the one-minute release panel."""
from argparse import ArgumentParser
import json
from pathlib import Path
from runpy import run_path
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from capture import GAMES, ROLES, REGISTRATION, digest, read, save


def compare_opening(args, views, moves):
    from evidence import Recordings

    source = HERE / "episodes" / args.game / "0"
    reference = read(source / "capture.json")
    archive = source / "pictures.tar.xz"
    assert digest(archive) == reference["archive"]["sha256"]
    assert reference["players"][args.role]["notebook"] == args.pin
    with TemporaryDirectory() as tmp:
        root = Path(tmp) / "camera"
        count = Recordings(args.benchmarks).restore(archive, ROLES, root)
        assert count == reference["archive"]["pictures"]
        folder = root / args.role
        prior = [key for row in read(folder / "pictures.json") for _, key in row["recent"]]
        turns = map(json.loads, (folder / "turns.jsonl").read_bytes().splitlines())
        replies = [[row["tool"], row["params"]] for row in turns]
        assert len(prior) == 1196 and len(replies) == 299
        assert prior == views[:1196] and replies == moves[:299]
    return reference["players"][args.role]["scores"]["60"]["points"]


def run(args):
    rounds = args.benchmarks / "round-entry"
    plan = rounds / "paired-controls/transfer/registration.json"
    assert digest(plan) == REGISTRATION
    case = dict(read(plan)["games"][args.game], seconds=600)
    args.pin = read(HERE / "episodes/summary.json")["players"][args.role]
    args.notebook = getattr(args, args.role)
    assert digest(args.notebook) == args.pin
    sys.path.insert(0, str(rounds / "one-key"))
    import counter
    import panel
    from regrade import Judge

    folder = args.output / args.game / args.role
    if args.mode == "play":
        folder.parent.mkdir(parents=True, exist_ok=True)
        with (folder.parent / (args.role + ".log")).open("x") as log:
            panel.play(args, case, args.notebook, folder, log)

    judge = Judge(args.benchmarks, args.kit, args.cache)
    player = judge.identity(args.notebook)
    judge.installed(folder / "notebook", player)
    card, views, moves = judge.measure(folder, case, args.role, player)
    assert len(views) == 11996 and len(moves) == 2999
    first = compare_opening(args, views, moves)
    readings = [judge.read_score((folder / "pictures" / (key + ".jpg")).read_bytes()) for key in views]
    scores = [counter.best(readings[:minute * 1200 - 4])["points"] for minute in range(1, 11)]
    assert scores[0] == first and scores[-1] == card["scores"]["600"]["points"]
    frame = card["scores"]["600"]["frame"]
    for key in views[frame - 2:frame]:
        assert digest(folder / "pictures" / (key + ".jpg")) == key

    server = rounds / "sampled-history/duration.py"
    assert digest(server) == "50580123050a018e5c6e5cc0401fdaf2c6d78b1d8dc54f0834218865dfa95fcf"
    with TemporaryDirectory() as tmp:
        replay = run_path(str(server))["replay"](args, judge, folder, card, player, Path(tmp) / "book")
    assert replay["matching"] == 2999
    result = dict(game=args.game, role=args.role, seconds=600, minute_peaks=scores,
                  matched_first_minute=299, replay=replay, card=card)
    path = folder.with_suffix(".json")
    if args.mode == "play":
        save(path, result)
    else:
        assert read(path) == result
    print(args.game, args.role, scores, replay["matching"])


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("mode", choices=("play", "check"))
    for key in ("benchmarks", "kit", "source", "cache", "parent", "candidate", "output"):
        cli.add_argument(key, type=lambda path: Path(path).resolve())
    cli.add_argument("game", choices=GAMES)
    cli.add_argument("role", choices=ROLES)
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Use python -I -B with assertions enabled")
    run(cli.parse_args())
