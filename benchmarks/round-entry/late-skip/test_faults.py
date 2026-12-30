"""Exercise late one-key deliveries through the installed player, using recorded JPEGs."""
from argparse import ArgumentParser
from copy import deepcopy
from dataclasses import asdict
import json
from pathlib import Path
from runpy import run_path
import sys


def delayed(records, start, gap, tool="skip"):
    """Retain four current pictures and ask the kit to sample the intervening ones."""
    from gga.game import counted_frame, effect_point, pick_history

    latency = (gap - 3) / 20
    run = start + 1
    received = counted_frame(run, start, latency, 20)
    end = 4 * effect_point(received, start // 4, 4)
    assert end == start + gap
    earlier = []
    for tick in range(start + 4, end, 4):
        packet, _ = records.pop(tick)
        earlier.extend((round(t * 20), t, image) for t, image in packet["frames"])
    kept = pick_history(earlier, start + 1, end - 4)
    assert len(kept) == min(8, gap - 4)
    records[end] = deepcopy(records[end])
    packet = records[end][0]
    packet["history"] = [(t, image) for _, t, image in kept]
    packet["last_action"].update(tool=tool, frame=end, received_frame=received,
                                 run_frame=run, wall_latency_s=latency)
    return packet


def check(play, name, records, through, expected, player=None):
    from agent import Agent

    player = player or Agent()
    assert through in records
    presses = []
    for tick, (packet, tools) in records.items():
        if tick > through:
            break
        action = play(player, packet, tools)
        if tick in expected:
            target = "press_key", {"key": "Space", "hold_ms": expected[tick]}
            presses.append([tick, expected[tick]])
        else:
            target = "skip", {}
        assert action == target, (name, tick, action, target)
    assert len(presses) == len(expected)
    return presses


def shift_opening(source, gap):
    """Extend the title, then replay the original response starting at the later key-down."""
    records = dict(source)
    end = 4 + gap
    offset = gap - 4
    for tick in range(8, 92 + offset + 1, 4):
        records[tick] = deepcopy(source[tick])
        packet = records[tick][0]
        original = source[max(8, tick - offset)][0]
        aligned = zip(packet["frames"], original["frames"], strict=True)
        packet["frames"] = [(t, image) for (t, _), (_, image) in aligned]
        packet["image"] = original["image"]
        packet["held"] = original["held"]
        packet["program_left_s"] = original["program_left_s"]
        packet["program"] = deepcopy(original["program"])
        for item in packet["program"]:
            item["start_frame"] += offset
            item["end_frame"] += offset
    delayed(records, 4, gap, "press_key")
    assert records[end][0]["program"][0]["start_frame"] == end
    return records


def count_cases(play, source):
    results = {}
    for gap in (8, 12, 16):
        records = dict(source)
        delayed(records, 92 - gap, gap)
        results[f"skip_{gap}"] = check(play, gap, records, 92, {4: 100, 92: 100})
        records = shift_opening(source, gap)
        answer = 92 + gap - 4
        results[f"opening_{gap}"] = check(play, "shifted opening", records, answer,
                                          {4: 100, answer: 100})

    records = dict(source)
    for start, gap in ((8, 8), (16, 12), (28, 16), (76, 16)):
        delayed(records, start, gap)
    results["consecutive"] = check(play, "consecutive", records, 92, {4: 100, 92: 100})
    records = dict(source)
    delayed(records, 88, 8)
    results["still_visible"] = check(play, "still visible", records, 96, {4: 100, 96: 100})
    records = dict(source)
    delayed(records, 88, 16)
    results["sampled_visible"] = check(play, "sampled visible", records, 104, {4: 100, 104: 100})

    # The same long gap either ends just in time or misses the visible 1.
    records = dict(source)
    delayed(records, 80, 64)
    results["last_visible"] = check(play, "last visible", records, 144, {4: 100, 144: 100})
    records = dict(source)
    packet = delayed(records, 88, 64)
    assert any(image == source[92][0]["image"] for _, image in packet["history"])
    assert all(image != source[92][0]["image"] for _, image in packet["frames"])
    results["expired"] = check(play, "expired", records, 168, {4: 100})
    return results


def faults(packet, catalog):
    """Each variation damages just one aspect of the delayed packet."""
    receipt = packet["last_action"]
    yield "missing receipt", dict(packet, last_action={}), catalog
    for name, change in {
        "refusal": dict(ok=False, refused=True),
        "refusal flag": dict(refused=True),
        "dropped": dict(dropped=[{"code": "release_failed"}]),
        "replacement": dict(replaced=True),
        "error": dict(error="refused"),
        "notice": dict(notice="replaced"),
        "other tool": dict(tool="press_key"),
        "earlier effect": dict(frame=20),
        "noninteger effect": dict(frame=24.0),
        "run before handoff": dict(run_frame=8),
        "run after receipt": dict(run_frame=22),
        "early receipt": dict(received_frame=19),
        "receipt at effect": dict(received_frame=24),
        "noninteger receipt": dict(received_frame=21.0),
    }.items():
        yield name, dict(packet, last_action=dict(receipt, **change)), catalog
    for name in ("press_key", "skip"):
        tools = [tool for tool in catalog if tool["name"] != name]
        assert len(tools) + 1 == len(catalog)
        yield "missing " + name, packet, tools
    for key, value in (("grid_frames", 8), ("fps", 25), ("width", 644), ("watchdog_frames", 201),
                       ("controls", "Wait."), ("description", "Avoid pressing Space.")):
        yield key, dict(packet, info=dict(packet["info"], **{key: value})), catalog
    for key, value in (("keys", ["B"]), ("buttons", ["left"]), ("pointer", [0, 0])):
        yield key, dict(packet, held=dict(packet["held"], **{key: value})), catalog
    yield "elapsed clock", dict(packet, elapsed_s=1.201), catalog
    yield "remaining hold", dict(packet, program_left_s=.05), catalog
    neutral, = packet["program"]
    assert packet["info"]["watchdog_frames"] == 200 and neutral["end_frame"] == 210
    longer = dict(packet["info"], watchdog_frames=220)
    yield "changed watchdog and tail", dict(packet, info=longer, program=[dict(neutral, end_frame=230)]), catalog
    for name, program in {
        "missing tail": [],
        "duplicate neutral": [neutral, neutral],
        "stray neutral": [dict(neutral, start_frame=12)],
        "extended tail": [dict(neutral, end_frame=211)],
        "queued key": [dict(neutral, keys=["Space"])],
        "queued pointer": [dict(neutral, x=1, y=1)],
    }.items():
        yield name, dict(packet, program=program), catalog
    for field in ("frames", "history"):
        samples = packet[field]
        t, image = samples[1]
        for name, bad in {
            "missing": samples[1:],
            "duplicate": [samples[0], *samples[:-1]],
            "reversed": samples[::-1],
            "clock": [samples[0], (t + .001, image), *samples[2:]],
            "invalid JPEG": [samples[0], (t, b"broken"), *samples[2:]],
        }.items():
            yield field + " " + name, dict(packet, **{field: bad}), catalog
    earlier = packet["history"][0][1]
    assert earlier != packet["image"]
    yield "wrong current image", dict(packet, image=earlier), catalog


def interruptions(play, source):
    from agent import Agent

    records = dict(source)
    delayed(records, 8, 16)
    results = {}
    for name, packet, catalog in faults(*records[24]):
        damaged = dict(records)
        damaged[24] = packet, catalog
        player = Agent()
        results[name] = check(play, name, damaged, 100, {4: 100}, player)
        check(play, "clock reset after " + name, source, 92, {4: 100, 92: 100}, player)

    packet, catalog = records[28]
    neutral, = packet["program"]
    for name, item in {
        "missing skip after gap": (packet, [tool for tool in catalog if tool["name"] != "skip"]),
        "changed release after gap": (dict(packet, program=[dict(neutral, start_frame=15)]), catalog),
    }.items():
        damaged = dict(records)
        damaged[28] = item
        results[name] = check(play, name, damaged, 100, {4: 100})

    records = shift_opening(source, 12)
    packet, tools = records[16]
    down, neutral = packet["program"]
    for name, change in {
        "replaced key": dict(held=dict(packet["held"], keys=["B"]), program=[dict(down, keys=["B"]), neutral]),
        "old start": dict(program=[dict(down, start_frame=8), neutral]),
        "premature release": dict(held=dict(packet["held"], keys=[])),
        "lost press": dict(last_action=dict(packet["last_action"], tool="skip")),
        "short hold": dict(program_left_s=.05),
    }.items():
        damaged = dict(records)
        damaged[16] = dict(packet, **change), tools
        results[name] = check(play, name, damaged, 100, {4: 100})
    return results


def motion_cases(play, benchmarks, count):
    from agent import Agent

    prior = run_path(str(benchmarks / "round-entry/first-round/test_play.py"))
    study = prior["pinned"](prior["PRIOR"] / "episodes/summary.json", prior["SUMMARY"])
    lift = prior["prefix"](benchmarks, "liftup", study["games"]["liftup"])
    source = {packet["frame"]: (packet, [asdict(t) for t in tools]) for packet, tools, _ in lift}
    records = dict(source)
    packet = delayed(records, 8, 8)
    fresh = check(play, "fresh motion", records, 16, {4: 100, 16: 400})
    image = packet["history"][-1][1]
    packet.update(image=image, frames=[(t, image) for t, _ in packet["frames"]])
    resumed = check(play, "motion only in history", records, 20, {4: 100, 20: 400})

    # The original camera played no second press. Construct the confirmed program
    # for the observed 400 ms reply, retaining the pictures as a timing fixture.
    records = dict(source)
    down, neutral = source[8][0]["program"]
    down = dict(down, start_frame=20, end_frame=28)
    watchdog = source[8][0]["info"]["watchdog_frames"]
    neutral = dict(neutral, start_frame=28, end_frame=28 + watchdog)
    for tick in range(20, 33, 4):
        records[tick] = deepcopy(source[tick])
        packet = records[tick][0]
        packet["program"] = [neutral]
        if tick < 28:
            packet["program"] = [down, neutral]
            packet["held"]["keys"] = ["Space"]
            packet["program_left_s"] = (28 - tick) / 20
    delayed(records, 12, 8, "press_key")
    held = check(play, "late hold", records, 32, {4: 100, 12: 400, 32: 400})
    player = Agent()
    check(play, "still holding", records, 24, {4: 100, 12: 400}, player)
    reset = check(play, "clock reset during hold", count, 92, {4: 100, 92: 100}, player)
    delayed(records, 20, 12)
    released = check(play, "skip across release", records, 32, {4: 100, 12: 400, 32: 400})
    return dict(fresh=fresh, stale_then_fresh=resumed, delayed_hold=held,
                skip_past_release=released, count_after_reset=reset)


def main(args):
    root = args.benchmarks / "round-entry/still-questions"
    replay = run_path(str(root / "replay.py"))
    counter = run_path(str(root / "test_counter.py"))
    counter["opening"]["installed"](args)
    history, digest = counter["puzzles"]["camera"](args, counter["replay"])
    source = {packet["frame"]: (packet, tools) for packet, tools in history}
    play = replay["play"]
    normal = check(play, "normal", source, 92, {4: 100, 92: 100})
    return dict(notebook=args.pin, count_requests=digest, normal=normal,
                count=count_cases(play, source), liftup=motion_cases(play, args.benchmarks, source),
                interruptions=interruptions(play, source))


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for key in ("benchmarks", "kit", "build"):
        cli.add_argument(key, type=lambda value: Path(value).resolve())
    cli.add_argument("pin")
    args = cli.parse_args()
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Use python -I -B with assertions enabled")
    print(json.dumps(main(args), indent=2))
