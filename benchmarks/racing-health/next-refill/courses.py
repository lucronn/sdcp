"""Play independent rendered courses with each frozen controller in its own process."""
import argparse
from hashlib import sha256
import gzip
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent


def play(args, *, directory=HERE, seed_start=81371, seed_step=509):
    sys.path[:0] = [str(args.source), str(args.sdk), str(HERE.parent/'courses')]
    import agent
    from fast_courses import FastCourse
    ids = json.loads((directory/'builds.json').read_bytes())
    for filename in ('agent.py','mask_windows.py'):
        assert sha256((args.source/filename).read_bytes()).hexdigest() == ids[filename][args.role]
    args.output.mkdir(parents=True, exist_ok=True)
    results = []
    with gzip.open(args.output/(args.role+'.jsonl.gz'),'xt') as journal:
        for index in range(8):
            seed = seed_start+seed_step*index
            game = FastCourse(seed,False)
            game.rates = ([6,9,12,15,18,21], [12,15,18,21,24], [6])[index%3]
            driver = agent.Agent()
            while game.tick < 900 and game.hp > 0:
                obs = game.observation()
                action = driver.step(obs, [])
                assert action.tool in ('skip','sequence')
                tick = game.tick
                game.advance(action)
                row = [index,tick,sha256(obs.image).hexdigest(),action.tool,action.params,
                       game.tick,game.score,round(game.hp,5),game.hits,game.potions]
                journal.write(json.dumps(row,separators=(',',':'))+'\n')
            results.append(dict(seed=seed,ticks=game.tick,score=game.score,health=round(game.hp,5),
                                hits=game.hits,pickups=game.potions))
    (args.output/(args.role+'.json')).write_text(json.dumps(results,indent=2)+'\n')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('role',choices=['installed','candidate'])
    for n in ('source','sdk','output'):
        p.add_argument(n,type=lambda value:Path(value).resolve())
    play(p.parse_args())
