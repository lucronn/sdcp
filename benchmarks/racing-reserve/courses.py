"""Play paired entrants on twelve new courses using the published JPEG course fixture."""

import gzip
import json
import subprocess
import sys
from hashlib import sha256
from pathlib import Path


def play(runtime, kit, fixture, index, output, first_seed=50021, seed_step=1223):
    sys.path[:0] = [str(runtime), str(kit), str(fixture)]
    import agent
    from fast_courses import FastCourse

    game = FastCourse(first_seed + seed_step * index, False)
    game.rates = ([6, 9, 12, 15, 18, 21], [12, 15, 18, 21, 24], [6])[index % 3]
    driver = agent.Agent()
    rows = []
    while game.tick < 1100 and game.hp > 0:
        observation = game.observation()
        frame = game.tick
        action = driver.step(observation, [])
        assert action.tool in ("skip", "sequence")
        image = sha256(observation.image).hexdigest()
        game.advance(action)
        rows.append(
            [
                frame,
                image,
                action.tool,
                action.params,
                [game.tick, game.score, round(game.hp, 5), game.hits, game.potions],
            ]
        )
    result = dict(
        seed=game.seed,
        rates=game.rates,
        source=sha256((runtime / "agent.py").read_bytes()).hexdigest(),
        turns=rows,
    )
    output.write_bytes(
        gzip.compress(
            (json.dumps(result, separators=(",", ":")) + "\n").encode(), mtime=0
        )
    )


def compare(root, kit, fixture, output, first_seed=50021, seed_step=1223):
    output.mkdir(exist_ok=False)
    for index in range(12):
        for mode in ("base", "trial") if index % 2 == 0 else ("trial", "base"):
            target = output / f"{index:02d}-{mode}.json.gz"
            subprocess.run(
                [
                    sys.executable,
                    __file__,
                    "one",
                    root / (mode + "-runtime"),
                    kit,
                    fixture,
                    str(index),
                    target,
                    str(first_seed),
                    str(seed_step),
                ],
                check=True,
            )
            row = json.loads(gzip.decompress(target.read_bytes()))["turns"][-1][-1]
            print(index, mode, row, flush=True)


if __name__ == "__main__":
    if sys.argv[1] == "one":
        play(
            *map(Path, sys.argv[2:5]),
            int(sys.argv[5]),
            Path(sys.argv[6]),
            *map(int, sys.argv[7:]),
        )
    else:
        compare(*map(Path, sys.argv[1:5]), *map(int, sys.argv[5:]))
