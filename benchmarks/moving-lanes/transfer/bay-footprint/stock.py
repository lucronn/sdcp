"""Check the release and trial's decisions against the four native organizer logs."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

from play import CANDIDATE
from full_game import PARENT as SELECTED


def audit(root, *, driver=CANDIDATE, comparison=SELECTED['notebook']):
    def read(path):
        return json.loads((root/path).read_bytes())
    def lines(path):
        return [json.loads(line) for line in (root/path).read_bytes().splitlines()]

    pair=read('comparison/comparison.json')
    assert pair['driver_notebook']==driver and pair['comparison_notebook']==comparison
    compared=lines('comparison/turns.jsonl')
    games={}
    for native in read('gga_run_details.json')['per_game_results']:
        game=native['game_id']
        turns=lines(f'games/{game}/turns.jsonl')
        other=[row for row in compared if row['game']==game]
        receipt=read(f'games/{game}/practice.json')
        assert len(turns)==native['steps']==receipt['steps']
        matches=sum(row['frame']==turn['frame'] and row['image_sha256']==turn['image_sha256']
                    and row['driver']==row.get('comparison')=={k:turn[k] for k in ('tool','params')}
                    for row,turn in zip(other,turns))
        games[game]=dict(game_s=receipt['game_s'], drawn=native['picture_stats']['drawn'],
                         turns=len(turns), matched=matches, compared=len(other),
                         missed=receipt['decision_grid']['unobserved_points'],status=native['status'],
                         refused=receipt['refused'],dropped=receipt['dropped'],callback_errors=receipt['agent_errors'],
                         action_errors=native['action_errors'],input_timeouts=native['render_stats']['input_timeouts'],
                         turns_digest=sha256((root/f'games/{game}/turns.jsonl').read_bytes()).hexdigest())
    assert set(games)=={'off_line','blarglike','cavebots','asteroid_capitalist'}
    return dict(pair=pair,games=games,matched_all=pair['status']=='matched_observations'
                and all(row['status']=='ok' and row['turns']==row['compared']==row['matched']==149
                        and row['drawn']==600 and row['game_s']==30 and not any(row[k] for k in
                        ('missed','refused','dropped','callback_errors','action_errors','input_timeouts'))
                        for row in games.values()))


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('root',type=Path)
    cli.add_argument('--driver',default=CANDIDATE)
    cli.add_argument('--comparison',default=SELECTED['notebook'])
    args=cli.parse_args()
    print(json.dumps(audit(args.root,driver=args.driver,comparison=args.comparison),indent=2))
