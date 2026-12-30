"""Replay one installed notebook on the twelve registered games and both archived wordings."""
from argparse import ArgumentParser
from contextlib import contextmanager
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import sys
from tempfile import TemporaryDirectory
from time import perf_counter_ns


REGISTRATION = "00cfce393522c79f96351262ed5b33c0c4189196ad65c1582570b9a3f2b7add1"
SUMMARY = "4e76b012c948bf884642410923fbfb42f6f0516bd2c56cff60fed5beec2522d2"
R34 = "126f1f6c57d599c4e08c39f85e48a8b904266b225f9187fc55cb06ef842f1293"


def read(path):
    return json.loads(path.read_bytes())


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def physical(tool, params):
    if tool == "skip" and params == {}:
        return 0
    if tool == "press_key" and params.get("key") == "Space" and not set(params) - {"key", "hold_ms"}:
        return params.get("hold_ms", 100)
    raise ValueError(f"Unexpected one-button action {tool!r} {params!r}")


@contextmanager
def recordings(benchmarks, archive, result):
    from evidence import Recordings

    with TemporaryDirectory() as tmp:
        root = Path(tmp).resolve()
        count = Recordings(benchmarks).restore(archive, result["order"], root)
        assert count == result["archive"]["pictures"]
        yield {role: root / role for role in ("usual", "r33")}


def replay(judge, folder, case, recorded, role, targets, times):
    from agent import Agent
    from gga.protocol import Observation, ToolSpec

    # The referee first proves the entire source recording, including scores,
    # input states, receipts and request serialization, independent of our replies.
    assert all(digest(folder / name) == pin for name, pin in recorded["evidence"].items())
    owner = dict(notebook=recorded["notebook"], modules={"agent.py": recorded["agent"]})
    card, _, _ = judge.measure(folder, case, role, owner)
    assert card == recorded and (card["steps"], card["receipts"], card["pictures"]) == (299, 298, 1196)
    players = {kind: Agent() for kind in targets}
    answers = {kind: dict(matched=0, first_difference=None) for kind in targets}
    wires = {kind: sha256() for kind in targets}
    for turn, context, packet, catalog, _ in judge.camera(folder, 299, judge.serialize):
        assert packet["info"]["controls"] == case["registry"]["controls"]
        reference = physical(turn["tool"], turn["params"])
        for kind, replacement in targets.items():
            answer = answers[kind]
            if answer["first_difference"] is not None:
                continue
            data = deepcopy(packet)
            data["info"]["controls"] = replacement
            if replacement == packet["info"]["controls"]:
                wire = context["wire_sha256"]
            else:
                req = judge.serialize("predict", {"observation": data, "tools": catalog})
                wire = sha256(req.SerializeToString(deterministic=True)).hexdigest()
                assert wire != context["wire_sha256"]
            wires[kind].update(bytes.fromhex(wire))
            obs, tools = Observation(**data), [ToolSpec(**t) for t in catalog]
            start = perf_counter_ns()
            action = players[kind].step(obs, tools)
            times[kind].append(perf_counter_ns() - start)
            if (action.meta or {}).get("error"):
                raise ValueError(f"Agent error at {obs.frame}")
            requested = physical(action.tool, judge.validate(action.tool, action.params, *case["viewport"]))
            if requested != reference:
                answer["first_difference"] = dict(frame=obs.frame, recorded_ms=reference, proposed_ms=requested)
                continue
            answer["matched"] += 1
        if all(row["first_difference"] is not None for row in answers.values()):
            break
    scores = {s: row["points"] for s, row in card["scores"].items()}
    for kind, answer in answers.items():
        answer["requests"] = wires[kind].hexdigest()
        answer["supported_archived_scores"] = scores if answer["matched"] == 299 else None
        if answer["matched"] == 299 and targets[kind] == case["registry"]["controls"]:
            assert answer["requests"] == card["ordered_requests"]
    return dict(role=role, scores=scores, recorded_requests=card["ordered_requests"],
                recorded_notebook=card["notebook"], steps=299, following_receipts=298, pictures=1196, replies=answers)


def compare(args):
    study = args.benchmarks / "round-entry"
    transfer = study / "restart-phrases/transfer"
    assert digest(transfer / "registration.json") == REGISTRATION and digest(transfer / "summary.json") == SUMMARY
    plan, results = read(transfer / "registration.json"), read(transfer / "summary.json")
    assert results["registration"] == REGISTRATION and len(plan["names"]) == 12
    notebook, modules = args.build / "sdcp-contest.ipynb", args.build / "modules"
    book = read(args.build / "build.json")
    expected = read(study / "late-road-reply/build.json")
    assert expected["notebook"] == R34 and digest(notebook) == book["notebook"]
    assert book["files"] == run_path(str(study / "late-road-reply/test_late.py"))["check_install"](notebook, modules)
    is_parent = book["notebook"] == R34
    if is_parent:
        assert book == expected
    else:
        assert book["previous"] == R34 and set(book["files"]) == set(expected["files"])
        assert {k for k in book["files"] if book["files"][k] != expected["files"][k]} == {"agent.py"}
    sys.path[:0] = [str(modules), str(args.kit), str(study / "one-key")]
    import agent
    from regrade import Judge

    assert Path(agent.__file__).resolve() == modules / "agent.py"
    judge = Judge(args.benchmarks, args.kit, args.cache)
    games, timings, recovered, retained = {}, {}, [], []
    for game in plan["names"]:
        case = plan["games"][game]
        folder = transfer / "games" / game
        pin = results["games"][game]["result"]
        assert digest(folder / "result.json") == pin
        result = read(folder / "result.json")
        assert result["registration"] == REGISTRATION and result["game"] == game
        archive = folder / "pictures.tar.xz"
        assert digest(archive) == result["archive"]["sha256"] and archive.stat().st_size == result["archive"]["bytes"]
        usual, alternate = case["usual_controls"], case["registry"]["controls"]
        assert usual != alternate and usual.splitlines()[1:] == alternate.splitlines()[1:]
        samples = {kind: [] for kind in ("usual", "alternate", "alternate_on_usual")}
        with recordings(args.benchmarks, archive, result) as paths:
            canonical = dict(case, registry=dict(case["registry"], controls=usual))
            old = replay(judge, paths["usual"], canonical, result["players"]["usual"], "usual",
                         {"usual": usual, "alternate_on_usual": alternate}, samples)
            new = replay(judge, paths["r33"], case, result["players"]["r33"], "r33", {"alternate": alternate}, samples)
        canonical_matches = old["replies"]["usual"]["matched"] == 299
        if is_parent:
            assert canonical_matches and new["replies"]["alternate"]["matched"] == 299
        silent = result["players"]["r33"]["calls"].get("press_key", 0) == 0 and old["scores"]["60"] > 0
        if silent and old["replies"]["alternate_on_usual"]["matched"] == 299:
            recovered.append(game)
        if new["scores"]["60"] > 0 and new["replies"]["alternate"]["matched"] == 299:
            retained.append(game)
        games[game] = dict(seed=case["seed"], source=pin, archive=result["archive"]["sha256"], previously_silent=silent,
                           canonical=old, alternate=new)
        timings[game] = {k: dict(calls=len(ns), median_ms=round(sorted(ns)[len(ns)//2]/1e6, 3),
                                max_ms=round(max(ns)/1e6, 3), over_grid=sum(i >= 200_000_000 for i in ns))
                         for k, ns in samples.items()}
        print(game, [r["matched"] for r in (*old["replies"].values(), *new["replies"].values())], flush=True)
    assert sum(r["previously_silent"] for r in games.values()) == 5
    positive = [g for g, r in games.items() if r["alternate"]["scores"]["60"] > 0]
    all_canonical = all(r["canonical"]["replies"]["usual"]["matched"] == 299 for r in games.values())
    report = dict(notebook=book["notebook"], agent=book["files"]["agent.py"], registration=REGISTRATION,
                  summary=SUMMARY, score_basis="Previously confirmed visible scores on complete matched recordings",
                  all_canonical=all_canonical, recovered=recovered, retained_positive=retained,
                  prior_positive=positive, historical_target_met=all_canonical and len(recovered) == 5 and retained == positive,
                  games=games)
    args.output.mkdir(parents=True, exist_ok=False)
    for name, data in (("comparison", report), ("timing", timings)):
        (args.output / (name + ".json")).write_text(json.dumps(data, indent=2, allow_nan=False) + "\n")


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for field in ("benchmarks", "kit", "cache", "build", "output"):
        cli.add_argument(field, type=lambda p: Path(p).resolve())
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Use python -I -B with assertions enabled")
    compare(cli.parse_args())
