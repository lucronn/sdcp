"""Reproduce the six familiar games and independently replay every changed trajectory."""
from argparse import ArgumentParser
from collections import Counter
import json
from pathlib import Path
from runpy import run_path
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from board_trial import inputs, paths


def restored(judge, recordings, case, source, role, root, player):
    from panel import digest, read

    capture = read(source / "capture.json")
    assert capture["player"] == player
    archive = source / "pictures.tar.xz"
    meta = capture["archive"]
    assert digest(archive) == meta["sha256"] and archive.stat().st_size == meta["bytes"]
    assert recordings.restore(archive, [role], root) == meta["pictures"]
    result = judge.measure(root / role, case, role, player)
    if role == "r29":
        reference = read(source / "result.json")
        assert reference["capture"] == digest(source / "capture.json")
        assert result[0] == reference["player"]
    else:
        assert capture["game"] == case["game"] and result[0] == capture["card"]
    return result


def observe(judge, folder, card):
    """Check the controller's inferred pivot against the recorded images on each learned turn."""
    from agent import Agent, BoardTurn, RingBoard
    from gga.protocol import Observation, ToolSpec

    player = Agent()
    transitions, decisions = [], []
    last = previous_picture = None
    for row, _, packet, catalog, _ in judge.camera(folder, card["steps"], judge.serialize):
        obs = Observation(**packet)
        reply = player.step(obs, [ToolSpec(**s) for s in catalog])
        assert not reply.meta.get("error") and (reply.tool, reply.params) == (row["tool"], row["params"])
        current = getattr(player.unfamiliar, "timing", None)
        turn = current.turn if current else None
        if turn is not None and last is None:
            before = RingBoard.read(previous_picture)
            after = RingBoard.read(obs.image, before.incoming)
            assert turn == BoardTurn.learn(before, after)
            assert not current.pending and current.launch < obs.frame - 4
            transitions.append(dict(delivered=obs.frame - 4, observed=obs.frame,
                                    center=list(turn.center), direction=turn.direction,
                                    cells=len(after.pieces), start_delay=current.start_delay,
                                    retained_launch=current.launch))
        if turn is not None and not obs.held["keys"]:
            scene = RingBoard.read(obs.image)
            steps = turn.choose(scene)
            assert bool(steps) == (reply.tool == "press_key")
            if steps or (steps == 0 and (not decisions or decisions[-1]["steps"] != 0)):
                decisions.append(dict(frame=obs.frame, steps=steps, marker=list(scene.incoming), rgb=list(scene.ink)))
        last = turn
        previous_picture = obs.image
    return dict(transitions=transitions, decisions=decisions)


def compare_game(args, judge, recordings, client, release, player, case, root):
    from ablation import follow
    from panel import digest, read
    from qualify import CANDIDATE
    from regrade import prefix
    from verify import replay

    name = case["game"]
    earlier = release / "rematch" / name
    prior = read(earlier / "capture.json")
    assert prior["player"]["notebook"] == CANDIDATE
    assert read(release / "repeat.json")["games"][name]["result"] == digest(earlier / "result.json")
    before = restored(judge, recordings, case, earlier, "r29", root, prior["player"])
    card = before[0]
    first = follow(judge, root / "r29", card)
    row = dict(parent_result=digest(earlier / "result.json"), parent=card["scores"], first=first)
    folder = root / "r29"
    if first["change"] is not None:
        target = args.results / name
        if not target.is_dir():
            raise ValueError(f"{name} needs a new SDK episode. First change on {first['change']}")
        after = restored(judge, recordings, case, target, "turn", root, player)
        folder = root / "turn"
        card = after[0]
        paired = prefix(before, after)
        assert first["change"] == paired["first_difference"]
        assert first["actual"] == after[2][first["matched"]]
        split = next((i for i, (a, b) in enumerate(zip(before[1], after[1], strict=True), 1) if a != b), None)
        assert split is None or split > paired["matched_pictures"]
        capture = read(target / "capture.json")
        row.update(capture=digest(target / "capture.json"), paired=paired,
                   first_different_picture=split, invalid=capture["invalid"],
                   live_ms=card["relay_ms"], study=observe(judge, folder, card))
    else:
        assert first["matched"] == 299
    reply = replay(client, judge, folder, card)
    assert reply["matched"] == card["steps"] == 299 and card["receipts"] == 298 and card["pictures"] == 1196
    assert reply["latency"]["at_least_200_ms"] == 0
    row.update(scores=card["scores"], replay=reply)
    print(name, first["change"], card["scores"]["60"]["points"], reply["latency"], file=sys.stderr, flush=True)
    return row


def compare(args):
    judge, plan, player = inputs(args)
    from evidence import Recordings
    from panel import digest, read

    recordings = Recordings(args.benchmarks)
    server = run_path(str(args.benchmarks / "submission-output/episode-boundaries/rehearse.py"))["server"]
    # The server loader also registers a practice folder containing an older paddle.py.
    sys.path[:0] = [str(args.build / "modules"), str(args.source)]
    import agent

    assert digest(Path(agent.__file__)) == player["modules"]["agent.py"]
    release = args.benchmarks / "round-entry/score-feedback"
    results = {}
    with TemporaryDirectory() as temp:
        stage = Path(temp).resolve() / "server"
        with server(args.source, args.kit, args.build / "sdcp-contest.ipynb", stage) as (client, _):
            judge.installed(stage, player)
            for name in plan["names"]:
                case = plan["games"][name]
                with TemporaryDirectory() as dest:
                    results[name] = compare_game(args, judge, recordings, client, release, player, case, Path(dest))
            judge.installed(stage, player)
    assert len(results) == 6
    totals = Counter()
    for row in results.values():
        totals.update(replayed=row["replay"]["matched"], live=int("capture" in row),
                      invalid=len(row.get("invalid", [])))
        old, new = row["parent"]["60"]["points"], row["scores"]["60"]["points"]
        totals.update(wins=int(new > old), losses=int(new < old), ties=int(new == old), scored=int(new > 0))
    report = dict(build=digest(args.build / "build.json"), notebook=player["notebook"], totals=dict(totals),
                  games=results)
    # A second independent run can have different durations. Check both deadlines.
    if args.reference:
        expected = read(args.reference)
        for name, row in results.items():
            timing = expected["games"][name]["replay"]["latency"]
            assert timing["at_least_200_ms"] == 0 and timing["maximum_ms"] < 200
            row["replay"]["latency"] = timing
        assert report == expected
    return report


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    paths(parser)
    parser.add_argument("--reference", type=Path)
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        parser.error("Use python -I -B with assertions enabled")
    print(json.dumps(compare(parser.parse_args()), indent=2, allow_nan=False))
