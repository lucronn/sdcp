"""Verify the first attempts and the start-only controls from the pictured games."""

import json

from read_game import HERE, Game, game_over_reader, outcome, templates


def first_runs():
    fonts, terminal = templates(), game_over_reader()
    runs = {}
    for host in ("mac", "linux"):
        for case in ("installed", "control", "endurance"):
            name = host + "-" + case
            game = Game(HERE / (name + ".tar.xz"))
            runs[name] = outcome(game, case, fonts, terminal)[0]
    return {"games": runs}


if __name__ == "__main__":
    print(json.dumps(first_runs(), indent=2))
