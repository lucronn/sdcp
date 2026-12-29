"""Restore a full game, recompute its grades and replay every participant on its own SDK server."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
from runpy import run_path
from statistics import median
import sys
from tempfile import TemporaryDirectory
from time import perf_counter_ns

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from evidence import Recordings
from explain import timings
import match
from panel import digest, read
import registry
from regrade import Judge


def replay(client, judge, folder, card):
    from kaggle_evaluation.gga_gateway import _parse_action

    wires = sha256()
    durations = []
    calls = judge.camera(folder, card["steps"], client.serialize_request)
    for turn, context, packet, _, request in calls:
        wires.update(bytes.fromhex(context["wire_sha256"]))
        start = perf_counter_ns()
        reply = client.send("predict", request)
        durations.append(perf_counter_ns() - start)
        if (not isinstance(reply, dict) or not isinstance(reply.get("tool"), str)
                or not isinstance(reply.get("params"), dict) or (reply.get("meta") or {}).get("error")):
            raise ValueError(f"Invalid callback on frame {packet['frame']}")
        tool, params = _parse_action(reply)
        observed = (tool, judge.validate(tool, params, 640, 400))
        if observed != (turn["tool"], turn["params"]):
            raise ValueError(f"Action changed on frame {packet['frame']}")
    assert wires.hexdigest() == card["ordered_requests"]
    assert len(durations) == card["steps"]
    return dict(requests=wires.hexdigest(), matched=len(durations),
                latency=dict(median_ms=round(median(durations) / 1e6, 3),
                             maximum_ms=round(max(durations) / 1e6, 3),
                             at_least_200_ms=sum(value >= 200_000_000 for value in durations)))


def restored(args, judge, server, name, role, case, player, folder, original):
    score = judge.measure(folder, case, role, player)
    if score[0] != original:
        raise ValueError(f"Changed grade in {name}/{role}")
    book = args.books / (role + ".ipynb")
    assert digest(book) == player["notebook"]
    with TemporaryDirectory() as tmp:
        stage = Path(tmp).resolve() / "server"
        with server(args.source, args.kit, book, stage) as (client, _):
            judge.installed(stage, player)
            answer = replay(client, judge, folder, score[0])
            judge.installed(stage, player)
        if role == "r28":
            answer["feedback"] = timings(judge, folder, score[0], args.modules)
    print(name, role, answer["matched"], answer["latency"], flush=True)
    return score, answer


def verify(args, judge, server, plan, frozen, name):
    case = plan["games"][name]
    root = args.registration.parent / "games" / name
    result = read(root / "result.json")
    assert result["registration"] == args.pin and result["game"] == name and result["order"] == case["order"]
    archive = root / "pictures.tar.xz"
    assert result["archive"]["sha256"] == digest(archive)
    assert result["archive"]["bytes"] == archive.stat().st_size and result["archive"]["roles"] == len(registry.ORDER)
    measurements, replies = {}, {}
    with TemporaryDirectory() as tmp:
        restored_root = Path(tmp).resolve()
        count = Recordings(args.benchmarks).restore(archive, case["order"], restored_root)
        assert count == result["archive"]["pictures"]
        for role in case["order"]:
            measurements[role], replies[role] = restored(args, judge, server, name, role, case,
                                                        frozen["players"][role], restored_root / role,
                                                        result["players"][role])
    assert result == dict(result, **match.compare(measurements))
    report = dict(result=digest(root / "result.json"), game=name, replays=replies)
    path = root / "replay.json"
    if path.exists():
        recorded = read(path)
        for role, entry in recorded["replays"].items():
            assert entry["latency"]["at_least_200_ms"] == 0
            replies[role]["latency"] = entry["latency"]
        if recorded != report:
            raise ValueError("Replay differs from the retained report")
    elif args.record:
        registry.save(path, report)
    else:
        raise FileNotFoundError(path)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    match.arguments(parser)
    parser.add_argument("modules", type=lambda path: Path(path).resolve())
    parser.add_argument("games", nargs="*")
    parser.add_argument("--record", action="store_true")
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        parser.error("Run python -I -B with assertions enabled")
    args = parser.parse_args()
    judge = Judge(args.benchmarks, args.kit, args.cache)
    plan, frozen = registry.check(args, judge)
    assert all(digest(args.modules / filename) == pin
               for filename, pin in frozen["players"]["r28"]["modules"].items())
    sys.path.insert(0, str(args.source))
    server = run_path(str(args.benchmarks / "submission-output/episode-boundaries/rehearse.py"))["server"]
    for name in args.games or plan["names"]:
        verify(args, judge, server, plan, frozen, name)
