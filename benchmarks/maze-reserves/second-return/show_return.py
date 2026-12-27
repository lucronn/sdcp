"""Show the second return and the photographed end of each attempt."""
from argparse import ArgumentParser
import json
from pathlib import Path

from measure_return import FORK, HERE, load, read, trial_game
from show_station import STAMP, encode, film, pictures

SIDES = (("detour", "Battery detour", film.ORANGE), ("trial", "Skip the repeat", film.MINT))


def closeup(shots, ticks, title, lead, *, labels=None, focus=None, arrived=False):
    image, draw = film.canvas(title, lead, STAMP + "GAME CAMERAS")
    for slot, (name, _, _) in enumerate(SIDES):
        tick = ticks[slot]
        data = shots[name][tick]
        center = focus if focus is not None else data[0]["maze_tiles"].index("@")
        film.pane(image, draw, slot, data, center, tick if arrived else None,
                  sides=SIDES, action_label=labels[slot] if labels else None)
    return image


def scenes(shots, report):
    games = report["games"]
    decision, *_ = games["trial"]["replay"]["decisions"]
    assert decision["frame"] == FORK and decision["reserve"] == 5 and decision["repeated"] == 3
    assert report["comparison"]["matched_pictures"] == 1007
    yield closeup(shots, (FORK - 16,) * 2, "Two wasted moves cost me a floor.",
                  "Watch the same robot with and without a check for repeated moves. Each step costs one charge.",
                  focus=289), 35
    for tick in range(FORK - 16, FORK, 4):
        yield closeup(shots, (tick,) * 2, "Up one. Down one.",
                      "Both players get back to the same square after spending two charge.", focus=289), 6
    yield closeup(shots, (FORK,) * 2, "Same 1,007 pictures. One different key.",
                  "I have 13 charge. The stairs are eight steps away. Another round trip makes it ten.",
                  labels=("Up again", "Down to the stairs"), focus=289), 44
    for tick in range(FORK + 4, FORK + 17, 4):
        yield closeup(shots, (tick,) * 2, "The second trip.",
                      "Watch the boxes. One player comes back to the same spot again.", focus=319), 6

    older, newer = [games[role]["crossing"] for role, _, _ in SIDES]
    a, b = older["floors"][2], newer["floors"][2]
    assert (a["floor"], b["floor"], a["battery"], b["battery"]) == (24, 24, 3, 5)
    assert a["nearest_battery"] == b["nearest_battery"] == 4
    entries = a["frame"], b["frame"]
    gap = entries[0] - entries[1]
    assert gap == 16
    for tick in range(FORK + 36, entries[0], 4):
        yield closeup(shots, (tick, tick - gap), "Same hallway, two extra moves in hand.",
                      "I lined up the two walks to the stairs. The game clocks are 0.8 seconds apart.",
                      focus=351), 3
    yield closeup(shots, entries, "The next battery is four steps away.",
                  "Two up. Two left. I have three charge on the left and five on the right.",
                  arrived=True), 36
    for step in range(4, 20, 4):
        ticks = tuple(t + step for t in entries)
        yield closeup(shots, ticks, "Same battery. Same route.",
                      "The robot on the left has enough charge to get within one step of the battery.",
                      focus=469), 6

    final = older["depleted"]
    pickup = newer["pickups"][-1]
    assert (final["frame"], final["floor"], final["battery"]) == (4132, 24, 0)
    assert (pickup["kind"], pickup["frame"], pickup["at"], pickup["prior_charge"], pickup["battery"]) == (
        "battery", 4124, 438, 2, 7)
    assert shots["trial"][4116][0]["maze_tiles"][438] == "b"
    assert shots["trial"][4124][0]["maze_tiles"][438] == "@"
    stops = {"detour": final, "trial": newer["floors"][3]}
    assert stops["trial"]["floor"] == 25
    yield closeup(shots, (4124, 4124), "The battery paid for the stairs.",
                  "At 206.2 seconds the new player lands on the battery. Its charge jumps from two to seven.",
                  labels=("Last move", "Battery collected"), focus=469), 34
    for tick in range(4128, stops["trial"]["frame"] + 1, 4):
        yield film.overview(shots, tick, stops, "UBUNTU", sides=SIDES, heading=(
            "Five steps to the stairs.", "The left camera stops at zero charge. On the right I have enough to reach floor 25.",
            STAMP + "FLOOR 24")), 4

    peaks = {host: games[host]["card"]["peak"] for host, _, _ in SIDES}
    before, after = [peaks[host] for host, _, _ in SIDES]
    finish = max(before["frame"], after["frame"])
    captions = [f"{p['floor']} × {p['nutrients']} = {p['score']:,}" for p in (before, after)]
    yield film.overview(shots, finish, peaks, "UBUNTU", sides=SIDES, freeze=True,
                        heading=("Two moves saved. One more floor.",
                                 "Floor × nutrients.     " + "          /          ".join(captions),
                                 STAMP + "BEST SCORES")), 42


def render(cache, destination):
    report = read(HERE / "results.json")
    shots = {}
    child = cache / "second-return"
    child.mkdir(exist_ok=True)
    for host, side, game in (("detour", cache, load("ubuntu", cache)),
                             ("trial", child, trial_game(child))):
        rows, _, card, camera, index = game
        assert card == report["games"][host]["card"]
        last = report["games"][host]["crossing"]["depleted"] if host == "detour" else card["peak"]
        requested = set(range(FORK - 16, last["frame"] + 1, 4))
        shots[host] = {row["frame"]: (row, jpeg) for row, jpeg in pictures(camera, index, side, rows)
                       if row["frame"] in requested}
        assert set(shots[host]) == requested
        assert shots[host][card["peak"]["frame"]][0]["image_sha256"] == card["peak"]["sha256"]
    return encode(shots, report, destination, scenes)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("cache", type=Path)
    cli.add_argument("destination", type=Path)
    args = cli.parse_args()
    if not __debug__:
        cli.error("Run with verification enabled")
    args.cache.mkdir(exist_ok=True, parents=True)
    print(json.dumps(render(args.cache, args.destination), indent=2))
