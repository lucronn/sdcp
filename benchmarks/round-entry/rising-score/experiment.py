"""Replay a single notebook on nine familiar games and audit its fast-start rule."""
from argparse import ArgumentParser
from collections import Counter
import json
from pathlib import Path
from runpy import run_path
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
from trial import arguments, panel


def previous(args, judge, archive, case, dest, restored):
    from panel import digest, read

    parent = args.benchmarks / "round-entry/score-feedback"
    name = case["game"]
    data = parent / "rematch" / name
    if data.exists():
        meta = read(data / "capture.json")
        log = read(parent / "repeat.json")["games"][name]
        assert log["result"] == digest(data / "result.json")
        grade = restored(judge, archive, case, data, "r29", dest, meta["player"])
        assert grade[0]["ordered_requests"] == log["requests"]
        return grade, log["feedback"], None
    data = parent / "games" / name
    live = read(data / "result.json")
    check = read(data / "replay.json")
    assert check["result"] == digest(data / "result.json")
    path = data / "pictures.tar.xz"
    assert digest(path) == live["archive"]["sha256"]
    assert archive.restore(path, live["order"], dest) == live["archive"]["pictures"]
    players = read(parent / "freeze.json")["players"]

    def restore(role):
        grade = judge.measure(dest / role, case, role, players[role])
        assert grade[0] == live["players"][role]
        return grade

    return restore("r29"), check["replays"]["r29"]["feedback"], restore("once")


def inspect(judge, folder, card):
    """Locate accepted starts and independently read both pictures behind each peak."""
    from agent import Agent, OneKeyTiming
    from gga.protocol import Observation, ToolSpec
    from panel import digest, read

    keys = [key for row in read(folder / "pictures.json") for _, key in row["recent"]]

    def score(frame):
        path = folder / "pictures" / (keys[frame - 1] + ".jpg")
        assert digest(path) == path.stem
        return judge.read_score(path.read_bytes())[0]

    agent = Agent()
    attempts = []
    for row, _, packet, catalog, _ in judge.camera(folder, card["steps"], judge.serialize):
        obs = Observation(**packet)
        reply = agent.step(obs, [ToolSpec(**item) for item in catalog])
        assert not reply.meta.get("error") and (reply.tool, reply.params) == (row["tool"], row["params"])
        state = agent.unfamiliar.timing
        assert state is not None and not state.interrupted
        if state.plan is None:
            continue
        points = state.points
        assert points is not None
        if not attempts or state.launch != attempts[-1]["delivered"]:
            attempts.append(dict(delivered=state.launch, plan=list(state.plan),
                                 released=state.plan == OneKeyTiming.RELEASED,
                                 opening=list(points.opening), rising=points.rising, peak=None))
        if points.at is not None:
            attempts[-1]["peak"] = dict(frame=points.at, value=points.peak)
    for attempt in attempts:
        peak = attempt["peak"]
        if peak is not None:
            tick = peak["frame"]
            assert tick >= attempt["delivered"] + 2
            peak["referee"] = [score(tick - 1), score(tick)]
            assert peak["referee"] == [peak["value"]] * 2
    return attempts


def old_timing(judge, folder, card, trace):
    """Test recognition on recorded starts, holding the original rhythm choices fixed."""
    from agent import OneKeyTiming

    plans = trace["schedules"]

    def choose(state):
        sample = plans[state.attempts]
        assert sample["launch"] == state.launch
        return tuple(sample["plan"])

    with patch.object(OneKeyTiming, "choose", choose):
        starts = inspect(judge, folder, card)
    assert len(starts) == len(plans)
    for start, old in zip(starts, plans, strict=True):
        start["previous_peak"] = old["peak"]["value"] if old["peak"] else None
    return starts


def first_change(older, newer):
    pairs = zip(older[1], newer[1], strict=True)
    return next((i for i, (a, b) in enumerate(pairs, 1) if a != b), None)


def compare_game(args, judge, case, player, archive, client, dest):
    from ablation import follow
    from panel import digest, read
    from regrade import prefix
    from verify import replay

    name = case["game"]
    # The SDK loader also imports a board-starts module named compare.
    restored = run_path(str(args.benchmarks / "round-entry/tap-response/compare.py"))["restored"]
    prior, trace, once = previous(args, judge, archive, case, dest, restored)
    folder = dest / "r29"
    card = prior[0]
    change = follow(judge, folder, card)
    starts = old_timing(judge, folder, card, trace)
    row = dict(parent=card["scores"], original_requests=card["ordered_requests"], first=change,
               fixed_plans=starts, rising=sum(a["rising"] for a in starts))
    if change["change"] is not None:
        source = args.results / name
        now = restored(judge, archive, case, source, "rise", dest, player)
        paired = prefix(prior, now)
        assert paired["first_difference"] == change["change"]
        assert change["actual"] == now[2][change["matched"]]
        first_picture = first_change(prior, now)
        assert first_picture is None or first_picture > paired["matched_pictures"]
        folder = dest / "rise"
        card = now[0]
        row.update(capture=digest(source / "capture.json"), first_picture=first_picture, paired=paired,
                   live_ms=card["relay_ms"], invalid=read(source / "capture.json")["invalid"],
                   live_choices=inspect(judge, folder, card))
        if once is not None:
            row["one_start"] = dict(scores=once[0]["scores"], paired=prefix(once, now),
                                    first_picture=first_change(once, now))
    else:
        assert change["matched"] == 299
    result = replay(client, judge, folder, card)
    assert result["matched"] == card["steps"] == 299 and card["pictures"] == 1196 and card["receipts"] == 298
    assert result["latency"]["at_least_200_ms"] == 0
    print(name, row["rising"], change["change"], card["scores"]["60"]["points"],
          result["latency"], file=sys.stderr, flush=True)
    row.update(scores=card["scores"], replay=result)
    return row


def study(args):
    judge, plan, player = panel(args)
    from evidence import Recordings
    from panel import digest, read

    server = run_path(str(args.benchmarks / "submission-output/episode-boundaries/rehearse.py"))["server"]
    sys.path[:0] = [str(args.build / "modules"), str(args.source)]
    import agent

    assert digest(Path(agent.__file__)) == player["modules"]["agent.py"]
    archive = Recordings(args.benchmarks)
    games = {}
    with TemporaryDirectory() as temp:
        stage = Path(temp) / "server"
        with server(args.source, args.kit, args.build / "sdcp-contest.ipynb", stage) as (client, _):
            judge.installed(stage, player)
            for name in plan["names"]:
                with TemporaryDirectory() as scratch:
                    games[name] = compare_game(args, judge, plan["games"][name], player, archive,
                                               client, Path(scratch))
            judge.installed(stage, player)
    totals = Counter()
    for row in games.values():
        old, new = row["parent"]["60"]["points"], row["scores"]["60"]["points"]
        totals.update(replayed=row["replay"]["matched"], fresh=int("capture" in row),
                      wins=int(new > old), ties=int(old == new), losses=int(new < old),
                      invalid=len(row.get("invalid", [])))
    report = dict(notebook=player["notebook"], build=digest(args.build / "build.json"),
                  totals=dict(totals), games=games)
    if args.reference:
        reference = read(args.reference)
        for name, row in games.items():
            timed = reference["games"][name]["replay"]["latency"]
            assert timed["at_least_200_ms"] == 0 and timed["maximum_ms"] < 200
            row["replay"]["latency"] = timed
        assert report == reference
    return report


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    arguments(cli)
    cli.add_argument("--reference", type=Path)
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Run python -I -B with assertions enabled")
    print(json.dumps(study(cli.parse_args()), indent=2, allow_nan=False))
