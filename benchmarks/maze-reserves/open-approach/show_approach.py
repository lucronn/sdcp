"""Compare the original approach and the first Ubuntu trial on the December 6 practice maze."""
from argparse import ArgumentParser
import json
from pathlib import Path

from measure_open import FORK, HERE, earlier, read, trial_game
from show_station import STAMP, encode, film, pictures

SIDES = (("parent", "Earlier player", film.ORANGE), ("trial", "New route", film.MINT))


def closeup(shots, ticks, title, caption, *, labels=None, focus=None):
    image, draw = film.canvas(title, caption, STAMP + "GAME CAMERAS")
    for slot, (role, _, _) in enumerate(SIDES):
        data = shots[role][ticks[slot]]
        center = focus if focus is not None else data[0]["maze_tiles"].index("@")
        film.pane(image, draw, slot, data, center, None, sides=SIDES,
                  action_label=labels[slot] if labels else None)
    return image


def scenes(shots, report):
    peaks = {name: report[name]["card"]["peak"] for name, _, _ in SIDES}
    first, second = peaks["parent"], peaks["trial"]
    assert report["comparison"]["matched_pictures"] == 1003
    assert [shots[side][FORK][0]["key"] for side in peaks] == ["ArrowUp", "ArrowDown"]
    assert (first["frame"], first["score"], first["floor"], first["nutrients"]) == (4164, 1075, 25, 43)
    assert (second["frame"], second["score"], second["floor"], second["nutrients"]) == (4428, 1080, 24, 45)
    assert report["trial"]["crossing"]["depleted"]["frame"] == second["frame"]
    assert not report["fresh_boards"]

    yield closeup(shots, (FORK, FORK), "I traded a floor for five points.",
                  "Both players saw the same 1,003 pictures. This is the first time they sent different keys.",
                  focus=289), 39
    for tick in range(FORK + 4, FORK + 17, 4):
        yield closeup(shots, (tick, tick), "One went up. One went down.",
                      "I changed how SDCP decides whether to chase a moving flower.", focus=319), 6

    def full(tick, title, caption, *, freeze=False):
        return film.overview(shots, tick, peaks, "UBUNTU", freeze=freeze, sides=SIDES,
                             heading=(title, caption, STAMP + "PRACTICE MAZE"))

    for tick in range(4032, 4124, 4):
        yield full(tick, "The paths split on floor 23.",
                   "Watch the circles. The earlier player heads for the stairs. The new one goes back for food."), 2

    for role, kind, charge in (("parent", "battery", 7), ("trial", "flower", 12)):
        hit, = [p for p in report[role]["crossing"]["pickups"] if p["frame"] == 4124]
        assert (hit["kind"], hit["prior_charge"], hit["battery"]) == (kind, 2, charge)
    yield closeup(shots, (4124, 4124), "Both were down to two charge.",
                  "At 206.2 seconds one picks up a battery. The other catches a flower.",
                  labels=("Battery  +5", "Flower  +10")), 36

    for tick in range(4128, 4165, 4):
        yield full(tick, "The earlier player makes it to floor 25.",
                   "Its score is 25 floors × 43 nutrients. I’ll pause the left camera at that score."), 3
    for tick in range(4168, 4232, 4):
        yield full(tick, "The new player is still on floor 23.",
                   "A second flower brings its food count to 45. It needs one more floor to pull ahead."), 2
    for tick in range(4232, 4420, 4):
        yield full(tick, "One last trip to the stairs.",
                   "The right camera is running at twice the game speed. The left is paused at 1,075."), 1
    last = shots["trial"][4420][0]
    assert last["key"] == "ArrowRight" and last["hud"]["battery"] == 1
    assert last["maze_tiles"][last["maze_tiles"].index("@") + 1] == ">"
    yield closeup(shots, (4164, 4420), "One step away. One charge left.",
                  "The earlier player is paused at its best score. On the right the next move costs the last charge.",
                  labels=("Paused", "Right")), 31
    yield full(4428, "Floor 24. Zero charge. Five points ahead.",
               "25 × 43 = 1,075.     24 × 45 = 1,080.     I required floor 25 as well, so I kept the current player.",
               freeze=True), 46


def render(cache, destination):
    report = read(HERE / "results.json")
    shots = {}
    for role, folder, game in (("parent", cache / "second-return", earlier(cache)),
                               ("trial", cache, trial_game(cache))):
        rows, _, card, camera, index = game
        assert card == report[role]["card"]
        end = card["peak"]["frame"]
        requested = set(range(FORK, end + 1, 4))
        shots[role] = {row["frame"]: (row, jpeg) for row, jpeg in pictures(camera, index, folder, rows)
                       if row["frame"] in requested}
        assert set(shots[role]) == requested
        assert shots[role][end][0]["image_sha256"] == card["peak"]["sha256"]
    return encode(shots, report, destination, scenes)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("cache", type=Path)
    cli.add_argument("destination", type=Path)
    if not __debug__:
        cli.error("Run with assertions enabled")
    args = cli.parse_args()
    args.cache.mkdir(exist_ok=True, parents=True)
    print(json.dumps(render(args.cache, args.destination), indent=2))
