"""Check a frozen instruction deck at the ordinary player entry on an original opening packet."""
from argparse import ArgumentParser
from functools import partial
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import sys
from tempfile import TemporaryDirectory


ORIGINAL = "Press Space to start or retry after game over."
PREFIX = "Space is the only button. "
LEGENDS = ("[Tap] Jump\n[Hold] Fly", "[Hold] Walk", "[Tap] Turn")
FIXED = {
    "restart-phrases/phrases.json": "07935357b4236a903d5397b536c91ee44283e29afb9f704cb35e7524c093985f",
    "restart-phrases/transfer/registration.json": "00cfce393522c79f96351262ed5b33c0c4189196ad65c1582570b9a3f2b7add1",
    "control-reader/cases.json": "aa949c8f37eeba86b99710040b5d4fefe028b0bb772f053a39e410d9e6f2708a",
    "control-reader/train.py": "2779a4ff2f2d5f57bdcb449bdface04522a12d07e04e7e082119fac8e6d62aa8",
    "restart-phrases/transfer/games/divarr/result.json":
        "bd485b1b23f09c4c08865c69b2c2bc03c3fdf1be5a895df8cd5db998721d033f",
}
GROUPS = ("eligible", "adverse")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def check_deck(study, deck, *, fresh):
    for rel, expected in FIXED.items():
        require(digest(study / rel) == expected, f"Changed reference {rel}")
    training = run_path(str(study / "control-reader/train.py"))
    normalized = training["normalized"]
    earlier = [s for group in training["examples"]() for s, _ in group]
    earlier += [line for author in read(study / "control-reader/cases.json")
                for group in GROUPS for line in author[group]]
    earlier += [s for author in read(study / "restart-phrases/phrases.json") for s in author]
    earlier += [ORIGINAL, "Press Space to start, and again after dying."]
    seen = {normalized(s) for s in earlier}
    authors = read(deck)
    require(isinstance(authors, list) and len(authors) == (2 if fresh else 3), "Unexpected number of authors")
    lines = set()
    for i, author in enumerate(authors):
        require(set(author) == set(GROUPS), f"Invalid author groups {i+1}")
        for group in GROUPS:
            require(isinstance(author[group], list) and len(author[group]) == 8, f"Incomplete {group} group")
            for phrase in author[group]:
                require(isinstance(phrase, str) and phrase.strip() == phrase and 4 <= len(phrase) <= 320
                        and not set("\n\r[]").intersection(phrase), "Expected one unwrapped lifecycle instruction")
                value = normalized(phrase)
                require(value not in lines and (not fresh or value not in seen), "Repeated or seen instruction")
                lines.add(value)
    return authors


def opening(benchmarks, kit):
    sys.path[:0] = [str(kit), str(benchmarks / "round-entry/one-key")]
    from evidence import Recordings
    from kaggle_evaluation.core.relay import Client

    source = benchmarks / "round-entry/restart-phrases/transfer/games/divarr"
    manifest = read(source / "result.json")
    archive = source / "pictures.tar.xz"
    require(manifest["archive"]["sha256"] == digest(archive), "Wrong camera archive")
    reader = Recordings(benchmarks)
    camera = run_path(str(benchmarks / "unfamiliar-paddle/camera_replay.py"))["camera_turns"]
    with TemporaryDirectory() as temp:
        dest = Path(temp) / "restored"
        require(reader.restore(archive, manifest["order"], dest) == manifest["archive"]["pictures"],
                "Incomplete restored archive")
        with_stream = camera(dest / "usual", manifest["players"]["usual"]["steps"], partial(Client.serialize_request, None))
        try:
            turn, context, obs, catalog, _ = next(with_stream)
        finally:
            with_stream.close()
    require(turn["frame"] == 4 and obs["info"]["controls"].startswith(PREFIX + ORIGINAL + "\n")
            and not obs["last_action"] and not obs["program"], "Wrong opening camera")
    return obs, catalog, context["wire_sha256"]


def inspect(player, protocol, original, tools, text, legend):
    info = dict(original["info"], controls=PREFIX + text + "\n" + legend)
    obs = protocol.Observation(**dict(original, info=info))
    plan = player.single_key_plan(info["controls"].lower(), info["description"].lower())
    bot = player.Agent()
    move = bot.step(obs, tools)
    protocol.validate(move.tool, move.params, info["width"], info["height"])
    timing = getattr(bot.unfamiliar, "timing", None)
    mode = None if timing is None else dict(key=timing.key, paired=timing.paired,
                                          jump_tracking=timing.lift is not None, shooting=timing.shooting,
                                          schedules=timing.plans)
    return dict(plan=plan, timing=mode, action=[move.tool, move.params])


def evaluate(args):
    study = args.benchmarks / "round-entry"
    authors = check_deck(study, args.deck, fresh=not args.previous)
    require(digest(args.build / "sdcp-contest.ipynb") == args.pin, "Wrong player notebook")
    verify = run_path(str(study / "late-road-reply/test_late.py"))["check_install"]
    modules = verify(args.build / "sdcp-contest.ipynb", args.build / "modules")
    packet, catalog, wire = opening(args.benchmarks, args.kit)
    sys.path.insert(0, str(args.build / "modules"))
    import agent
    from gga import protocol

    require(Path(agent.__file__).resolve() == args.build / "modules/agent.py", "Wrong installed agent")
    tools = [protocol.ToolSpec(**x) for x in catalog]
    control = [inspect(agent, protocol, packet, tools, ORIGINAL, legend) for legend in LEGENDS]
    require(all(c["plan"] and c["timing"] and c["action"][0] == "press_key" for c in control),
            "Canonical player cannot operate on a test legend")
    rows = []
    for i, author in enumerate(authors, 1):
        for group in GROUPS:
            for j, text in enumerate(author[group], 1):
                states = [inspect(agent, protocol, packet, tools, text, legend) for legend in LEGENDS]
                same = [s == c for s, c in zip(states, control, strict=True)]
                active = [s["timing"] is not None for s in states]
                plans = [s["plan"] is not None for s in states]
                rows.append(dict(author=i, index=j, group=group, line=text, states=states, canonical=same,
                                 timing_enabled=active, plan_recognized=plans))
    positive = [row for row in rows if row["group"] == "eligible"]
    adverse = [row for row in rows if row["group"] == "adverse"]
    return dict(player=args.pin, agent=modules["agent.py"], input_deck=digest(args.deck), reference=FIXED,
                legends=LEGENDS, canonical=control, original_camera_request=wire,
                totals=dict(valid=len(positive), adverse=len(adverse),
                            valid_matching_all_legends=sum(all(r["canonical"]) for r in positive),
                            adverse_timed_on_any_legend=sum(any(r["timing_enabled"]) for r in adverse),
                            adverse_plan_on_any_legend=sum(any(r["plan_recognized"]) for r in adverse),
                            ordinary_opening_on_any_adverse=sum(any(s["action"][0] == "press_key" for s in r["states"])
                                                               for r in adverse)),
                rows=rows)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("benchmarks", "kit", "build", "deck", "output"):
        cli.add_argument(name, type=lambda s: Path(s).resolve())
    cli.add_argument("pin", help="Expected SHA-256 of the exact notebook")
    cli.add_argument("--previous", action="store_true", help="Replay the prior public 48-line study")
    args = cli.parse_args()
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Use python -I -B with assertions")
    if args.previous:
        require(digest(args.deck) == FIXED["control-reader/cases.json"], "Expected known development deck")
    report = evaluate(args)
    with args.output.open("x") as output:
        print(json.dumps(report, indent=2), file=output)
    print(json.dumps(report["totals"]))
