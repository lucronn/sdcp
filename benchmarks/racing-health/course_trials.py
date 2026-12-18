"""Play two frozen agent sources on twelve independent JPEG courses."""
import gzip
import hashlib
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE/'courses'))
from fast_courses import FastCourse
from generated import policy


def make_course(i):
    game = FastCourse(38101 + 409*i, False)
    game.rates = ([6, 9, 12, 15, 18, 21], [12, 15, 18, 21, 24], [6])[i%3]
    return game


def state(game):
    return [game.tick, game.score, round(game.hp, 5), game.hits, game.potions]


def play(i, name, constructor, out):
    game = make_course(i)
    driver = constructor()
    log = out / f'{i:02d}-{name}.jsonl.gz'
    with gzip.open(log, 'xt') as dest:
        while game.tick < 1100 and game.hp > 0:
            obs = game.observation()
            frame = game.tick
            action = driver.step(obs, [])
            assert action.tool in ('skip', 'sequence')
            game.advance(action)
            record = [frame, hashlib.sha256(obs.image).hexdigest(), action.tool, action.params, state(game)]
            dest.write(json.dumps(record, separators=(',', ':'))+'\n')
    return state(game)


if __name__ == '__main__':
    base, variant, output = map(Path, sys.argv[1:])
    output.mkdir()
    drivers = {'base': policy(base), 'variant': policy(variant)}
    for i in range(12):
        order = ('base','variant') if i%2 == 0 else ('variant','base')
        for name in order:
            print(i,name,play(i,name,drivers[name],output),flush=True)
