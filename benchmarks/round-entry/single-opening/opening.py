"""Replay original anonymous first requests and follow only supported input histories."""
from argparse import ArgumentParser
from contextlib import closing
from functools import partial
from hashlib import sha256
from pathlib import Path
from runpy import run_path
from tempfile import TemporaryDirectory
import json
import sys

HERE = Path(__file__).resolve().parent
panel = run_path(str(HERE / "panel.py"))
digest, read, require, pinned = (panel[k] for k in ("digest", "read", "require", "pinned"))
language = run_path(str(HERE.parent / "round-instructions/language.py"))
previous = run_path(str(HERE.parent / "round-roles/opening.py"))
SOURCE = "67f9529acff0ee03d5ef3c4d938819de2aeebc174c9a49ad2060285ad815f563"
START = "Tap Space to begin your first attempt."
CASES = (
    ("opening", START, 100),
    ("single", "To start your first round, tap Space once.", 100),
    ("ready", "Ready to start? Press Space once.", 100),
    ("loss", "Press Space to begin. After a loss, there are no more attempts.", 100),
    ("retry only", "When you lose, tap Space once for a rematch.", 0),
    ("conditional", "Tap Space to begin when the lights come on.", 0),
    ("conditional suffix", START + " Only when the light is green.", 0),
    ("wrong button", "Tap Enter to begin your first attempt.", 0),
    ("future key conflict", START + " If you lose, tap Enter to start over.", 0),
    ("double", "Tap Space twice to begin your first attempt.", 0),
    ("held", "Hold Space down to begin your first attempt.", 0),
    ("automatic", "The first round starts automatically.", 0),
    ("unbound", "Press it to start the game.", 0),
    ("negative", "Never press Space to begin your first attempt.", 0),
    ("other purpose", "Press Space to view the high scores.", 0),
    ("two purposes", START + " Tap Space to select a map.", 0),
)


def installed(args):
    verify = run_path(str(HERE.parent / "late-road-reply/test_late.py"))["check_install"]
    notebook = args.build / "sdcp-contest.ipynb"
    modules = args.build / "modules"
    files = verify(notebook, modules)
    require(digest(notebook) == args.pin, "Different notebook")
    sys.path[:0] = [str(modules), str(args.kit), str(args.benchmarks / "round-entry/one-key")]
    import agent
    require(Path(agent.__file__).resolve() == modules / "agent.py", "Wrong player import")
    return dict(notebook=args.pin, modules=files)


def cameras(benchmarks):
    from evidence import Recordings
    from kaggle_evaluation.core.relay import Client
    from gga import protocol

    source = benchmarks / "round-entry/one-key/games/teeter"
    manifest = pinned(source / "result.json", SOURCE)
    archive = source / "pictures.tar.xz"
    require(digest(archive) == manifest["archive"]["sha256"], "Different camera")
    camera = run_path(str(benchmarks / "unfamiliar-paddle/camera_replay.py"))["camera_turns"]
    tracks, pins = {}, {}
    with TemporaryDirectory() as tmp:
        root = Path(tmp) / "camera"
        count = Recordings(benchmarks).restore(archive, manifest["order"], root)
        require(count == manifest["archive"]["pictures"], "Incomplete pictures")
        for role in ("once", "r389"):
            card = manifest["players"][role]
            panel["verify_files"](root / role, card["evidence"])
            wires = sha256()
            frames = []
            with closing(camera(root / role, 299, partial(Client.serialize_request, None))) as turns:
                for turn, ctx, packet, catalog, _ in turns:
                    first = not frames
                    target = ("press_key", {"key": "Space"}) if first and role == "once" else ("skip", {})
                    require((turn["tool"], turn["params"]) == target, "Source action changed")
                    wires.update(bytes.fromhex(ctx["wire_sha256"]))
                    frames.append((packet, [protocol.ToolSpec(**t) for t in catalog]))
            require(len(frames) == 299 and wires.hexdigest() == card["ordered_requests"], "Bad input sequence")
            tracks[role] = frames
            pins[role] = wires.hexdigest()
    require(tracks["once"][0] == tracks["r389"][0], "Different opening request")
    return tracks, pins


def controls(line, legend):
    return language["PREFIX"] + line + "\n" + legend


def step(player, record, text, **changes):
    from gga import protocol

    packet, tools = record
    info = dict(packet["info"], controls=text)
    data = dict(packet, info=info)
    data.update(changes)
    obs = protocol.Observation(**data)
    action = player.step(obs, tools)
    protocol.validate(action.tool, action.params, obs.info["width"], obs.info["height"])
    require(not (action.meta or {}).get("error"), "Player error")
    return [action.tool, action.params]


def physical(action):
    tool, params = action
    if tool == "skip" and not params:
        return 0
    if tool == "press_key" and params.get("key") == "Space":
        return params.get("hold_ms", 100)
    return -1


def replay(tracks, text):
    import agent

    player = agent.Agent()
    first = step(player, tracks["once"][0], text)
    timed = getattr(player.unfamiliar, "timing", None) is not None
    press = physical(first)
    if press not in (0, 100):
        return dict(first=first, timed=timed, decisions=1, track=None, later=None)
    track = "once" if press else "r389"
    for i, record in enumerate(tracks[track][1:], 2):
        action = step(player, record, text)
        if physical(action) != 0:
            return dict(first=first, timed=timed, decisions=i, track=track,
                        later=dict(frame=record[0]["frame"], action=action))
    return dict(first=first, timed=timed, decisions=299, track=track, later=None)


def probe(args, tracks):
    import agent
    from gga import protocol

    old = HERE.parent / "round-roles"
    plan = pinned(old / "registration.json", panel["REGISTRATION"])
    summary = pinned(old / "episodes/summary.json", panel["SUMMARY"])
    openings = {}
    for name, case in plan["games"].items():
        turn, wire, data, catalog = previous["first_turn"](args.benchmarks, name, case, summary["games"][name])
        specs = [protocol.ToolSpec(**t) for t in catalog]
        bot = agent.Agent()
        first = step(bot, (data, specs), data["info"]["controls"])
        require(first == ["press_key", {"key": "Space", "hold_ms": 100}]
                and not getattr(bot.unfamiliar, "timing", None), name)
        openings[name] = dict(request=wire, recorded=[turn["tool"], turn["params"]], first=first)
    packet, tools = tracks["once"][0]
    legend = "[Tap] Jump\n[Hold] Fly"
    normal = controls(START, legend)
    results = {}
    for label, line, expected in CASES:
        reply = step(agent.Agent(), (packet, tools), controls(line, legend))
        require(physical(reply) == expected, f"{label} gave {reply}")
        results[label] = reply
    info = dict(packet["info"], controls=normal)
    invalid = {
        "prior action": dict(last_action={"tool": "skip"}),
        "held key": dict(held=dict(packet["held"], keys=["Space"])),
        "held mouse": dict(held=dict(packet["held"], buttons=["left"])),
        "missing held state": dict(held={}),
        "running": dict(program_left_s=0.2),
        "pending": dict(program=[{"keys": ["Space"]}]),
        "missing frame": dict(frames=packet["frames"][1:]),
        "misordered": dict(frames=packet["frames"][::-1]),
        "bad frame": dict(frames=[(0.05, b"bad")] + list(packet["frames"][1:])),
        "clock": dict(info=dict(info, fps=10)),
        "missing cadence": dict(info={k: v for k, v in info.items() if k != "grid_frames"}),
        "goal": dict(info=dict(info, description="Only play on a green light.")),
        "conflict": dict(info=dict(info, controls=normal + ". Press Z to start.")),
    }
    for name, changes in invalid.items():
        bot = agent.Agent()
        one = step(bot, (packet, tools), normal, **changes)
        two = step(bot, tracks["r389"][1], normal)
        require(physical(one) == physical(two) == 0, f"Invalid start {name}")
        results[name] = [one, two]
    missing = step(agent.Agent(), (packet, [t for t in tools if t.name != "press_key"]), normal)
    require(physical(missing) == 0, "Missing tool")
    results["missing tool"] = missing
    for label, index, changes in (
        ("accepted", 1, {}), ("delayed", 3, {}), ("missing receipt", 1, {"last_action": {}}),
        ("refused", 1, {"last_action": {"tool": "press_key", "ok": False, "refused": True}}),
    ):
        player = agent.Agent()
        replies = [step(player, tracks["once"][0], normal),
                   step(player, tracks["once"][index], normal, **changes),
                   step(player, tracks["once"][6], normal),
                   step(player, tracks["once"][0], normal)]
        require(list(map(physical, replies)) == [100, 0, 0, 100], label)
        results[label] = replies
    return dict(revision37=openings, focused=results)


def measure(args, tracks, identity):
    plan = pinned(args.plan / "registration.json", args.registration_sha)
    freeze = pinned(args.plan / "freeze.json", plan["freeze"])
    require(freeze["players"][args.role] == identity and freeze["source"]["opening.py"] == digest(Path(__file__)),
            "Player or verifier changed")
    deck = pinned(args.deck, plan["deck"])
    rows = []
    for author, groups in enumerate(deck, 1):
        for group in ("eligible", "adverse"):
            for index, line in enumerate(groups[group], 1):
                results = [replay(tracks, controls(line, legend)) for legend in language["LEGENDS"]]
                rows.append(dict(author=author, group=group, index=index, line=line, results=results))
    return dict(role=args.role, registration=args.registration_sha, deck=plan["deck"],
                legends=language["LEGENDS"], rows=rows)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    modes = cli.add_subparsers(dest="mode", required=True)
    for mode in ("probe", "measure"):
        sub = modes.add_parser(mode)
        for name in ("benchmarks", "kit", "build", "output"):
            sub.add_argument(name, type=lambda x: Path(x).resolve())
        sub.add_argument("pin")
        if mode == "measure":
            sub.add_argument("plan", type=Path)
            sub.add_argument("registration_sha")
            sub.add_argument("deck", type=Path)
            sub.add_argument("role", choices=("parent", "candidate"))
    args = cli.parse_args()
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Use python -I -B")
    identity = installed(args)
    tracks, pins = cameras(args.benchmarks)
    result = probe(args, tracks) if args.mode == "probe" else measure(args, tracks, identity)
    with args.output.open("x") as stream:
        print(json.dumps(dict(player=args.pin, camera=pins, **result), indent=2, allow_nan=False), file=stream)
    print(args.mode, args.pin, len(result.get("rows", result.get("focused", ()))))
