"""Check the installed player's first gameplay decision on revision 38 camera histories."""
from argparse import ArgumentParser
from contextlib import closing
from functools import partial
import json
from pathlib import Path
from runpy import run_path
import sys
from tempfile import TemporaryDirectory


PRIOR = Path(__file__).resolve().parents[1] / "single-opening"
opening = run_path(str(PRIOR / "opening.py"))
digest, pinned, step, physical = (opening[k] for k in ("digest", "pinned", "step", "physical"))
SUMMARY = "fab06ff19d791c1913b5df339ac899b75da1f7cace6aeee076bfa4b4b1db5588"
DECK_RESULTS = "4455d23dab2e5b4f5af3606dfee0c755078cc9ef3cea3ee3713786c9e3791c07"


def first_replies(benchmarks, parent):
    import agent

    previous = pinned(PRIOR / "openings-candidate.json", DECK_RESULTS)
    tracks, camera = opening["cameras"](benchmarks)
    assert previous["camera"] == camera and previous["player"] == parent
    packet = tracks["once"][0]
    matched = 0
    for row in previous["rows"]:
        for legend, result in zip(previous["legends"], row["results"], strict=True):
            text = opening["controls"](row["line"], legend)
            assert step(agent.Agent(), packet, text) == result["first"], text
            matched += 1
    assert matched == 96
    return matched


def prefix(benchmarks, name, game):
    from evidence import Recordings
    from gga.protocol import ToolSpec
    from kaggle_evaluation.core.relay import Client

    source = PRIOR / "episodes/games" / name
    card = pinned(source / "capture.json", game["capture"])
    archive = source / "pictures.tar.xz"
    assert digest(archive) == game["archive"]["sha256"]
    camera = run_path(str(benchmarks / "unfamiliar-paddle/camera_replay.py"))["camera_turns"]
    with TemporaryDirectory() as tmp:
        root = Path(tmp) / "camera"
        count = Recordings(benchmarks).restore(archive, card["order"], root)
        assert count == game["archive"]["pictures"]
        player = card["players"]["candidate"]
        opening["panel"]["verify_files"](root / "candidate", player["evidence"])
        turns = camera(root / "candidate", player["steps"], partial(Client.serialize_request, None))
        records = []
        with closing(turns):
            for row, context, packet, tools, _ in turns:
                assert packet["frame"] == 4 * (len(records) + 1)
                assert physical([row["tool"], row["params"]]) == (0 if records else 100)
                records.append((packet, [ToolSpec(**t) for t in tools], context["wire_sha256"]))
                if len(records) == 20:
                    break
        assert len(records) == 20
        return records


def reply(player, record, **changes):
    packet, tools, _ = record
    catalog = changes.pop("tools", tools)
    return physical(step(player, (packet, catalog), packet["info"]["controls"], **changes))


def first_difference(records, group):
    import agent

    player = agent.Agent()
    assert reply(player, records[0]) == 100
    delivery = records[1][0]
    assert delivery["last_action"]["ok"] and delivery["held"]["keys"] == ["Space"]
    assert reply(player, records[1]) == 0
    for record in records[2:]:
        packet, _, wire = record
        assert packet["held"]["keys"] == [] and packet["program_left_s"] == 0
        duration = reply(player, record)
        if duration:
            assert (group == "tap" and duration == 100) or (group == "hold" and duration >= 400)
            return dict(frame=packet["frame"], seconds=packet["elapsed_s"], request=wire,
                        recorded="skip", key="Space", hold_ms=duration)
    raise AssertionError("No gameplay action in the first 2.4 seconds")


def interruptions(records):
    """Inject a single fault, then offer the original moving pictures again."""
    import agent

    checks = {}
    delivery = records[1][0]
    receipt = delivery["last_action"]
    released, tools, _ = records[2]
    info = released["info"]
    frames = released["frames"]
    broken = {
        "missing receipt": {},
        "refused": dict(receipt, ok=False, refused=True),
        "dropped": dict(receipt, dropped=[{"code": "release_failed"}]),
        "replaced": dict(receipt, replaced=True),
        "wrong tool": dict(receipt, tool="skip"),
        "wrong frame": dict(receipt, frame=12),
    }
    faults = {name: {8: dict(last_action=value)} for name, value in broken.items()}
    faults["delayed"] = {8: None}
    faults["premature release"] = {8: dict(held=dict(delivery["held"], keys=[]))}
    for index, label in enumerate(("moving title", "motion at delivery")):
        packet = records[index][0]
        original = packet["frames"]
        # Introduce motion before the opening tap or on its delivery tick.
        early = original[:-1] + [(original[-1][0], released["image"])]
        faults[label] = {packet["frame"]: dict(image=released["image"], frames=early)}
    on_release = {
        "missing frame": dict(frames=frames[1:]),
        "corrupt frame": dict(frames=[(frames[0][0], b"bad")] + frames[1:]),
        "changed goal": dict(info=dict(info, description="Maximize your score.")),
        "changed controls": dict(info=dict(info, controls=opening["controls"](opening["START"], "[Tap] Turn"))),
        "changed viewport": dict(info=dict(info, width=info["width"] + 1)),
        "wrong cadence": dict(info=dict(info, grid_frames=2)),
        "busy key": dict(held=dict(released["held"], keys=["Space"])),
        "busy mouse": dict(held=dict(released["held"], buttons=["left"])),
        "busy program": dict(program_left_s=0.1),
        "conflicting program": dict(program=[dict(released["program"][0], keys=["Enter"])]),
        "unavailable press": dict(tools=[tool for tool in tools if tool.name != "press_key"]),
    }
    faults.update({name: {12: change} for name, change in on_release.items()})
    still = delivery["image"]
    faults["late motion"] = {
        p["frame"]: dict(image=still, frames=[(t, still) for t, _ in p["frames"]])
        for p, _, _ in records[2:6]
    }
    for name, changes in faults.items():
        player = agent.Agent()
        assert reply(player, records[0], **changes.get(4, {})) == 100
        for record in records[1:]:
            frame = record[0]["frame"]
            edit = changes.get(frame, {})
            if edit is not None:
                assert reply(player, record, **edit) == 0, (name, frame)
        assert reply(player, records[0]) == 100, ("game reset", name)
        checks[name] = "skipped through frame 48 and launched again on reset"
    return checks


def after_hold(records, first, pause):
    """Test only. Construct the receipt and held program after the recorded paths diverge."""
    import agent

    player = agent.Agent()
    issue = first["frame"]
    start = issue + 4
    stop = start + round(first["hold_ms"] / 50)
    hold, idle = records[1][0]["program"]
    hold = dict(hold, start_frame=start, end_frame=stop)
    idle = dict(idle, start_frame=stop, end_frame=stop + records[0][0]["info"]["watchdog_frames"])
    freeze = records[stop // 4 - 1][0]["image"]
    assert stop + 32 <= records[-1][0]["frame"]
    for record in records:
        packet = record[0]
        frame = packet["frame"]
        if frame <= issue:
            expected = {4: 100, issue: first["hold_ms"]}.get(frame, 0)
            assert reply(player, record) == expected
            continue
        held = frame < stop
        changes = dict(program=[hold, idle] if held else [idle],
                       held=dict(packet["held"], keys=["Space"] if held else []),
                       program_left_s=max(stop - frame, 0) / 20)
        if frame == start:
            changes["last_action"] = dict(packet["last_action"], tool="press_key")
        if pause and stop < frame <= stop + 24:
            changes.update(image=freeze, frames=[(t, freeze) for t, _ in packet["frames"]])
        if pause and frame == stop + 28:
            assert packet["image"] != freeze and len({im for _, im in packet["frames"]}) > 1
        duration = reply(player, record, **changes)
        if duration:
            assert not pause and not held and duration >= 400, (frame, duration)
            return dict(released=stop, next_hold=frame)
    assert pause, "Continuous motion should permit a second hold"
    return dict(released=stop, still_frames=24, first_moving_packet=stop + 28, skipped_through=frame)


def main():
    cli = ArgumentParser(description=__doc__)
    for name in ("benchmarks", "kit", "build", "output"):
        cli.add_argument(name, type=lambda path: Path(path).resolve())
    cli.add_argument("pin")
    args = cli.parse_args()
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Use python -I -B with assertions enabled")
    opening["installed"](args)
    summary = pinned(PRIOR / "episodes/summary.json", SUMMARY)
    parent = summary["players"]["candidate"]
    retained = first_replies(args.benchmarks, parent)
    games, checks = {}, {}
    for name in ("bwalls", "liftup"):
        game = summary["games"][name]
        records = prefix(args.benchmarks, name, game)
        games[name] = first_difference(records[:12], game["group"])
        checks[name] = interruptions(records[:12])
        if name == "liftup":
            checks[name]["continuous play"] = after_hold(records, games[name], False)
            checks[name]["motion after stillness"] = after_hold(records, games[name], True)
    report = dict(player=args.pin, parent=parent, summary=SUMMARY, retained=retained,
                  first_differences=games, checks=checks,
                  scope="Checks use edited histories for tests only. Original play stops at the first divergence.")
    with args.output.open("x") as stream:
        print(json.dumps(report, indent=2, allow_nan=False), file=stream)
    print(json.dumps(dict(retained=retained, first_differences=games, checks=sum(map(len, checks.values())))))


if __name__ == "__main__":
    main()
