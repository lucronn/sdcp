"""Compute first-attempt pictured scores, crash counts and input completeness on all five roads."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path

from race_pair import COURSES, STUDY, read
from cards import sheet
from score import road_result


def compare(root,sources):
    labels=read(STUDY/'card-labels.json')
    with ThreadPoolExecutor(max_workers=2) as pool:
        results={n:pool.submit(road_result,root/n,n,sources,labels,study=STUDY,courses=COURSES) for n in COURSES}
        roads={n:future.result() for n,future in results.items()}
    used={c['score_crop'] for r in roads.values() for role in ('release','trial') for c in r[role]['cards']}
    assert used==set(labels)
    e=roads['e']
    gates=dict(complete=all(r[role]['complete'] for r in roads.values() for role in ('release','trial')),
               release_repeated=(e['release']['game_overs'],e['release']['hud_best'],e['release']['final'],
                                 roads['a']['release']['best'],roads['stock']['release']['best'])==(5,117,86,165,169),
               e_clear=e['trial']['game_overs']==0,e_score_gain=e['score_gain']>0,
               refill_holds=roads['a']['score_gain']>=0 and roads['a']['extra_game_overs']<=0,
               stock_holds=roads['stock']['score_gain']>=0 and roads['stock']['extra_game_overs']<=0,
               fresh_total=roads['h']['score_gain']+roads['j']['score_gain']>=0,
               fresh_game_overs=all(roads[n]['extra_game_overs']<=0 for n in ('h','j')))
    return dict(roads=roads,gates=gates,qualifies_for_stock=all(gates.values()))


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('races',type=Path)
    cli.add_argument('sources',type=Path)
    cli.add_argument('--cards',type=Path)
    cli.add_argument('--output',type=Path)
    args=cli.parse_args()
    if args.cards:
        print(json.dumps(sheet(args.races,args.cards,pairs=COURSES)))
    if args.output:
        result=compare(args.races.resolve(),args.sources.resolve())
        args.output.write_text(json.dumps(result,indent=2)+'\n')
        print(result['gates'])
