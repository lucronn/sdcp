"""Compare the overlapping pictures and controls from the two September practice budgets."""
import argparse
import json
import tarfile

from verify import ARCHIVES, HERE, read_json


def game_turns(name, game):
    with tarfile.open(ARCHIVES[name]) as archive:
        saved = json.load(archive.extractfile('practice.json'))
        e = next(e for e in saved.get('episodes', [saved]) if e['game'] == game)
        assert e['practice_date'] == '2026-09-14'
        folder = e['evidence_directory'].rstrip('/')
        prefix = '' if folder == '.' else folder+'/'
        return e, list(map(json.loads, archive.extractfile(prefix+'turns.jsonl')))


def paired(short, long):
    assert len(short) <= len(long)
    assert [t['frame'] for t in short] == [t['frame'] for t in long[:len(short)]]
    images = [a['image_sha256'] == b['image_sha256'] for a,b in zip(short,long)]
    controls = [(a['tool'],a['params']) == (b['tool'],b['params']) for a,b in zip(short,long)]
    return dict(decisions=len(short), matching_pictures=sum(images), matching_controls=sum(controls),
                first_different_frame=next((a['frame'] for a,i,c in zip(short,images,controls) if not i or not c), None))


def comparison():
    maze, full = game_turns('september-maze','blarglike')
    short_maze, short = game_turns('september-circuit','blarglike')
    race, first = game_turns('single-race','off_line')
    short_race, second = game_turns('september-circuit','off_line')
    assert {x['notebook_sha256'] for x in (maze,short_maze,race,short_race)} == {maze['notebook_sha256']}
    full_opening, short_opening = maze['opening_layout'], short_maze['opening_layout']
    attempts = []
    for a in maze['maze_attempts']:
        best = a['peak'] or {}
        depletion = a['depletion'] or {}
        attempts.append(dict(attempt=a['ordinal'], origin=a['origin'], status=a['status'],
                             score=best.get('score'), floor=best.get('floor'), nutrients=best.get('nutrients'),
                             peak_s=best.get('seconds'), picture=best.get('image'), sha256=best.get('sha256'),
                             depleted_floor=depletion.get('floor'), depleted_s=depletion.get('seconds')))
    return dict(notebook_sha256=maze['notebook_sha256'], pictured_date=full_opening['pictured_date'],
                same_opening_walls=full_opening['walls']==short_opening['walls'],
                same_opening_frames=full_opening['images']==short_opening['images'],
                maze_attempts=attempts, maze_30s_vs_600s=paired(short,full), race_12s_vs_30s=paired(first,second))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write', action='store_true')
    args = parser.parse_args()
    target = HERE/'comparison.json'
    results = comparison()
    if args.write:
        target.write_text(json.dumps(results,indent=2)+'\n')
    else:
        assert results == read_json(target)
    print(json.dumps({k:v for k,v in results.items() if k != 'maze_attempts'}))
