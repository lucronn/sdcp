"""Replay two attempts by the selected player in one December 9 game."""
from argparse import ArgumentParser
from contextlib import contextmanager
from hashlib import sha256
import json
from pathlib import Path
from unittest.mock import patch

from check_return_series import HERE, OFFSETS, paid_step, position, read, witnessed
from check_repeat import check_kit
from fresh import load_case, replay_camera
from show_station import encode, film

SIDES = (("first", "First attempt", film.ORANGE), ("retry", "First retry", film.MINT))
STAMP = "DECEMBER 9     /     SELECTED PLAYER     /     UBUNTU"


def image(shots, ticks, title, lead, *, labels=None):
    canvas, draw = film.canvas(title, lead, STAMP)
    for slot, (name, _, _) in enumerate(SIDES):
        tick = ticks[slot]
        end = 288 if name == "first" else 928
        film.pane(canvas, draw, slot, shots[name][tick], 374, end, sides=SIDES,
                  action_label=labels[slot] if labels else None)
    return canvas


def scenes(shots, report):
    yield image(shots, (128, 880), "20 moves on the first try. Six on the retry.",
                "One notebook, one four-minute game. I lined up the two attempts at the same battery.",
                labels=("Right", "Down")), 40
    yield image(shots, (128, 880), "Either first step leaves three moves to the stairs.",
                "Right gets closer to a flower. I gave SDCP a different route to try if it ran out of charge.",
                labels=("Right", "Down")), 44
    for elapsed in range(4, 49, 4):
        yield image(shots, (128 + elapsed, 880 + elapsed), "Watch the stairs on the right.",
                    "The arrows show the keys SDCP sent. It spends one charge per step."), 5
    yield image(shots, (176, 928), "Six steps and the retry is upstairs.",
                "Both counters show 43 charge. On the left I’m still on the first floor."), 32
    for tick in range(180, 281, 4):
        yield image(shots, (tick, 928), "The first attempt is still going.",
                    "I paused the retry. On the left SDCP is getting its steps in."), 3
    yield image(shots, (288, 928), "Same floor. Same food. Fourteen more charge.",
                "The first walk took 8 seconds. On the retry it took 2.4 seconds."), 39
    peaks = report["peaks"]
    yield film.overview(shots, 3416, peaks, "UBUNTU", freeze=True, sides=SIDES,
                        heading=("The first attempt scored 12. The retry scored 300.",
                                 "More choices changed later. These are the best scores from the two attempts.",
                                 STAMP)), 42


def walk(rows, start, end):
    segment = rows[start // 4 - 1:end // 4]
    first, last = segment[0], segment[-1]
    assert first["frame"] == start and last["frame"] == end
    assert first["hud"] == dict(floor=1, battery=49, nutrients=2, score=2)
    assert position(first) == 402 and first["maze_tiles"][435] == ">"
    assert all(witnessed(a, b) for a, b in zip(segment, segment[1:]))
    keys = []
    for i in range(0, len(segment)-1, 2):
        order, wait, after = segment[i:i+3]
        keys.append(order["key"])
        assert wait["tool"] == "skip" and order["hud"] == wait["hud"]
        if after is last:
            assert position(order) + OFFSETS[order["key"]] == 435
            assert last["hud"]["floor"] == 2 and position(last) == 206
        else:
            assert paid_step(segment, i)
    cost = first["hud"]["battery"] - last["hud"]["battery"]
    assert cost == len(keys) and last["hud"]["nutrients"] == 2
    return dict(start=start, entered=end, elapsed_s=(end-start)/20, moves=len(keys),
                keys=keys, charge=last["hud"]["battery"])


def compare(rows, card):
    def at(frame):
        return rows[frame // 4 - 1]

    assert at(752)["key"] == "r" and at(752)["hud"]["battery"] == 0
    assert at(128)["maze_tiles"] == at(880)["maze_tiles"]
    assert at(128)["image_sha256"] != at(880)["image_sha256"]
    assert at(288)["maze_tiles"] == at(928)["maze_tiles"]
    paths = {"first": walk(rows, 128, 288), "retry": walk(rows, 880, 928)}
    assert [p["moves"] for p in paths.values()] == [20, 6]
    peaks = {}
    for (role, _, _), frame, attempt in zip(SIDES, (672, 3416), card["attempts"][:2], strict=True):
        assert frame == attempt["peak_frame"] and attempt["status"] == "depleted"
        peaks[role] = dict(frame=frame, jpeg=at(frame)["image_sha256"], **at(frame)["hud"])
    assert [p["score"] for p in peaks.values()] == [12, 300]
    return dict(paths=paths, peaks=peaks, restart=752)


def render(cache, installed, kit, destination):
    check_kit(kit)
    plan = read(HERE / "series.json")
    index = read(HERE / "series-archives.json")
    rows, _, card, pin, camera = load_case("dec09", "parent", plan, index, cache, study=HERE)
    assert card == read(HERE / "series-results.json")["boards"]["dec09"]["selected"]
    report = compare(rows, card)
    requested = {"first": set(range(128, 289, 4)) | {672}, "retry": set(range(880, 929, 4)) | {3416}}
    shots = {side: {} for side in requested}

    @contextmanager
    def observe(agent, decisions):
        step = agent.DungeonNavigator.step

        def capture(player, obs, *, require_match=False):
            starts = (128, 880)
            if obs.frame in starts:
                with patch.object(agent, "equal_charge_flower", wraps=agent.equal_charge_flower) as prefer, \
                     patch.object(agent, "dungeon_direction", wraps=agent.dungeon_direction) as direct:
                    reply = step(player, obs, require_match=require_match)
                if obs.frame == starts[0]:
                    assert prefer.call_count == 1 and prefer.call_args.args[-1] == "ArrowDown"
                    assert not direct.called
                else:
                    assert direct.call_count == 1 and not prefer.called
                board = rows[obs.frame // 4 - 1]["maze_tiles"]
                key = reply.params["key"]
                dest = position(rows[obs.frame // 4 - 1]) + OFFSETS[key]
                distance = agent.dungeon_routes(board, dest)[board.index(">")][0]
                routes = agent.dungeon_routes(board.replace(">", "#"), dest)
                flower = min(length for cell, (length, _) in routes.items() if board[cell] == "f")
                decisions.append(dict(frame=obs.frame, setting=player.setting, key=key,
                                      charge_planner=player.active_charge_route, flower_preference=prefer.called,
                                      steps_to_stairs=distance, steps_to_current_flower=flower))
            else:
                reply = step(player, obs, require_match=require_match)
            for name, frames in requested.items():
                if obs.frame in frames:
                    row = rows[obs.frame // 4 - 1]
                    assert row["image_sha256"] == sha256(obs.image).hexdigest()
                    shots[name][obs.frame] = row, obs.image
            return reply

        with patch.object(agent.DungeonNavigator, "step", capture):
            yield

    result = replay_camera(installed, kit, cache, camera, index, rows, pin, monitor=observe)
    assert result["matched"] == 1199 and result["first_change"] is None
    assert [d["key"] for d in result["decisions"]] == ["ArrowRight", "ArrowDown"]
    assert [d["steps_to_stairs"] for d in result["decisions"]] == [3, 3]
    assert [d["steps_to_current_flower"] for d in result["decisions"]] == [7, 9]
    assert all(set(shots[k]) == requested[k] for k in shots)
    return dict(**report, replay=result, **encode(shots, report, destination, scenes))


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    for name in ("cache", "installed", "kit", "destination"):
        parser.add_argument(name, type=Path)
    if not __debug__:
        parser.error("Run with assertions enabled")
    args = parser.parse_args()
    args.cache.mkdir(exist_ok=True, parents=True)
    print(json.dumps(render(**vars(args)), indent=2))
