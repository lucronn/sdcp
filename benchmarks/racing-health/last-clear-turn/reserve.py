"""Measure the visible health loss on uninterrupted off-stripe stretches of the released racer."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from statistics import median
import sys

HERE = Path(__file__).resolve().parent


def intervals(samples):
    segments = []
    current = []
    def finish():
        if len(current) >= 9:
            first, last = current[0], current[-1]
            rate = (first['h'] - last['h'])/(last['t'] - first['t'])
            segments.append(dict(first=first['t'],last=last['t'],initial=first['h'],final=last['h'],loss_per_tick=rate))
        current.clear()
    for sample in samples:
        clean = sample['on']=='purple' and not sample['hit'] and 0 < sample['h'] < 1
        if not clean or current and (sample['t']!=current[-1]['t']+1 or sample['h']>current[-1]['h']+.1):
            finish()
        if clean:
            current.append(sample)
    finish()
    return segments


def measured(folder,agent):
    from race_score import read_race_score, read_racing_line
    packets = map(json.loads,(folder/'packets.jsonl').read_bytes().splitlines())
    frames = {round(sec*20):key for row in packets for sec,key in row['frames']}
    for tick,key in sorted(frames.items()):
        raw = (folder/'pictures'/(key+'.jpg')).read_bytes()
        assert sha256(raw).hexdigest()==key
        board = agent.track_image(raw)
        colors = agent.race_colors(board)
        player = agent.track_player(colors.car,colors.filled)
        if player is None or read_race_score(board)[0] != 'racing':
            continue
        x,y,health = player
        hit = colors.hazards.crop((x-8,y-8,x+9,y+9)).getbbox() is not None
        yield dict(t=tick,h=health,on=read_racing_line(board),hit=hit)


def measure(root,players):
    sys.path[:0] = [str(players/'trial'),str(players/'kit')]
    import agent
    assert sha256(Path(agent.__file__).read_bytes()).hexdigest()==json.loads((HERE/'builds.json').read_bytes())['release']['agent']
    result = {r:intervals(measured(root/r/(r+'-trial'),agent)) for r in ('s','e','f','o','p','stock','q','r')}
    rates = [row['loss_per_tick'] for spans in result.values() for row in spans]
    return dict(stretches=result,count=len(rates),median_loss_per_tick=median(rates),rounded_trial_rate=.025)


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('races',type=Path)
    cli.add_argument('previous_players',type=Path)
    cli.add_argument('--check',action='store_true')
    a=cli.parse_args()
    result=measure(a.races.resolve(),a.previous_players.resolve())
    if a.check:
        assert result==json.loads((HERE/'reserve.json').read_bytes())
    else:
        (HERE/'reserve.json').write_text(json.dumps(result,indent=2)+'\n')
    print(result['count'],result['median_loss_per_tick'])
