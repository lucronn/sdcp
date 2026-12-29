"""Check organizer requests, action receipts and eight photographed lamps per game."""
from argparse import ArgumentParser
from collections import Counter
from functools import lru_cache, partial
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from runpy import run_path
from statistics import median
import sys

from PIL import Image, ImageStat


HERE = Path(__file__).resolve().parent
driver = run_path(str(HERE / "circuit.py"))
read, digest, save = driver["read"], driver["digest"], driver["save"]
GAMES, PLAYERS = driver["GAMES"], driver["PLAYERS"]


def readers(benchmarks, kit):
    sys.path.insert(0, str(kit))
    from gga.protocol import validate
    from kaggle_evaluation.core.relay import Client
    camera = run_path(str(benchmarks / "unfamiliar-paddle/camera_replay.py"))["camera_turns"]
    board = run_path(str(benchmarks / "board-starts/compare.py"))
    return board, camera, partial(Client.serialize_request, None), validate


def lamps(data):
    with Image.open(BytesIO(data)) as image:
        if image.format != "JPEG" or image.size != (640, 400):
            raise ValueError("Expected a 640 by 400 camera JPEG")
        image = image.convert("RGB")
        count = 0
        for i in range(8):
            x = 208 + 32 * i
            rgb = ImageStat.Stat(image.crop((x - 4, 12, x + 4, 20))).mean
            if min(rgb) >= 215:
                if count != i:
                    raise ValueError("Progress lights contain a gap")
                count += 1
            elif min(rgb) < 30 or max(rgb) > 115 or max(rgb)-min(rgb) > 42:
                raise ValueError(f"Unrecognized lamp {i + 1}: {rgb}")
    return count


def receipt(obs, previous):
    tick = obs["frame"]
    ack = obs["last_action"]
    if previous is None:
        assert not ack and not obs["program"]
        return
    assert ack["tool"] == previous["tool"] and ack["ok"] is True
    assert tick - 4 < ack["run_frame"] <= ack["received_frame"] <= ack["frame"] == tick
    assert not any(ack.get(k) for k in ("error", "dropped", "refused", "notice", "replaced"))


def measure(folder, case, pin, agent, tools, proof=False):
    board, camera, serialize, validate = tools
    if proof:
        case = dict(case, seconds=driver["PROBE_SECONDS"])
    practice, official = board["clock"](folder, case, pin)
    assert practice["source_sha256"] == agent and not any(practice["missed_reply_clocks"].values())
    steps = practice["steps"]
    schedule = {tick: (name, params) for tick, name, params in case["proof"]}
    visible = lru_cache(maxsize=16)(lamps)
    calls, wires = Counter(), sha256()
    events, images, moves, times = [], [], [], []
    current = size = 0
    previous = first = None
    stream = camera(folder, steps, serialize)
    for tick, (row, context, obs, _, _) in zip(range(4, steps * 4 + 1, 4), stream, strict=True):
        info = obs["info"]
        assert info["fps"] == row["fps"] == 20 and info["grid_frames"] == row["grid_frames"] == 4
        assert [info["width"], info["height"]] == case["viewport"]
        assert not {"title", "genre", "game", "game_id"}.intersection(info)
        assert all(info[key] == case["registry"][key] for key in ("controls", "description"))
        assert info["remaining_s"] == round(case["seconds"] - tick / 20, 1)
        assert obs["frame"] == tick and obs["elapsed_s"] == tick / 20
        assert obs["frames"][-1][1] == obs["image"] and row["image_bytes"] == len(obs["image"])
        assert 0 <= row["relay_ms"] < 200, (folder.name, tick, row["relay_ms"])
        receipt(obs, previous)
        for frame, (seconds, image) in zip(range(tick - 3, tick + 1), obs["frames"], strict=True):
            assert seconds == frame / 20
            images.append(sha256(image).hexdigest())
            count = visible(image)
            if count != current:
                if first is None or frame <= first or count != current + 1:
                    raise ValueError(f"Unexplained score in {folder.name} at frame {frame}")
                events.append(dict(frame=frame, score=count))
                current = count
        tool, params = row["tool"], row["params"]
        assert validate(tool, params, *case["viewport"]) == params
        if proof:
            assert (tool, params) == schedule.get(tick, ("skip", {}))
        if tool != "skip" and first is None:
            first = tick
        calls[tool] += 1
        times.append(row["relay_ms"])
        moves.append([tool, params])
        size += row["image_bytes"]
        wires.update(bytes.fromhex(context["wire_sha256"]))
        previous = row
    assert practice["frame_hashes"] == dict(frames=steps, jpeg_bytes=size)
    assert calls["skip"] == official["cadence_stats"]["skipped"]
    if proof and not events:
        raise ValueError(f"No visible progress for {case['game']} control")
    card = dict(notebook=pin, agent=agent, seed=case["seed"], steps=steps, receipts=steps - 1,
                pictures=len(images), distinct=len(set(images)), calls=dict(calls), first_action=first,
                active=steps - calls["skip"], score=current, events=events, unit=case["unit"],
                browser=official["render_stats"]["browser"], ordered_requests=wires.hexdigest(),
                relay_ms=dict(median=median(times), p95=sorted(times)[(95 * steps - 1)//100], maximum=max(times)),
                evidence={name: digest(folder / name) for name in board["FILES"]})
    return card, images, moves


def controls(lab, tools):
    cases = {name: driver["case_for"](name) for name in GAMES}
    cards = {}
    for name, case in cases.items():
        folder = lab / "pairs" / (name + "-proof")
        cards[name], _, _ = measure(folder, case, case["proof_book"], case["proof_agent"], tools, proof=True)
    return dict(cases=cases, verified=list(cards), observations=cards)


def paired(lab, plan, name, tools):
    cards, images, moves = {}, {}, {}
    case = plan["cases"][name]
    for role, pin in PLAYERS.items():
        folder = lab / "pairs" / f"{name}-{role}"
        cards[role], images[role], moves[role] = measure(folder, case, pin, plan["agents"][role]["agent.py"], tools)
    assert cards["ranked"]["browser"] == cards["practice"]["browser"]
    first = next((4 * i for i, (a, b) in enumerate(zip(*moves.values(), strict=True), 1) if a != b), None)
    prefix = first or len(images["ranked"])
    if images["ranked"][:prefix] != images["practice"][:prefix]:
        raise ValueError(f"{name}: pictures differ before the first action change")
    delta = cards["practice"]["score"] - cards["ranked"]["score"]
    result = "practice" if delta > 0 else "ranked" if delta < 0 else "tie"
    return dict(players=cards, first_difference=first, matched_pictures=prefix, winner=result)


def compare(lab, benchmarks, kit, pin):
    path = lab / "registration.json"
    if digest(path) != pin:
        raise ValueError("Use the registration hash published before play")
    plan = read(path)
    assert all(plan[k] == v for k, v in driver["inputs"](benchmarks, kit).items())
    tools = readers(benchmarks, kit)
    assert plan["controls"] == digest(lab / "controls.json")
    assert controls(lab, tools) == read(lab / "controls.json")
    games = {name: paired(lab, plan, name, tools) for name in GAMES}
    cards = [player for game in games.values() for player in game["players"].values()]
    wins = Counter(game["winner"] for game in games.values())
    progress = {role: [key for key, game in games.items() if game["players"][role]["score"] > 0]
                for role in PLAYERS}
    totals = {field: sum(card[field] for card in cards) for field in ("steps", "pictures", "receipts")}
    return dict(registration=pin, games=games, totals=totals, progress=progress,
                outcomes={k: wins[k] for k in (*PLAYERS, "tie")})


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for key in ("lab", "benchmarks", "kit", "output"):
        cli.add_argument(key, type=lambda p: Path(p).resolve())
    mode = cli.add_mutually_exclusive_group(required=True)
    mode.add_argument("--controls", action="store_true")
    mode.add_argument("--registration")
    args = cli.parse_args()
    if not __debug__ or not sys.flags.isolated or not sys.dont_write_bytecode:
        cli.error("Run python -I -B with assertions enabled")
    if args.controls:
        result = controls(args.lab, readers(args.benchmarks, args.kit))
        print({key: card["score"] for key, card in result["observations"].items()})
    else:
        result = compare(args.lab, args.benchmarks, args.kit, args.registration)
        print(result["totals"], result["progress"], result["outcomes"])
    save(args.output, result)
