"""Score independent Frogger runs from the original camera and organizer receipts."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
TRANSFER = HERE.parent
sys.path[:0] = [str(TRANSFER/'onward-logs'), str(TRANSFER/'open-bays'),
                str(TRANSFER/'river-edges/full-clock'), str(TRANSFER)]
from score_pair import banners
from compare import records, shared
from finish import final_landing
from occupied import changes
from bridge_review import review
from score import bay_bounds
from full_game import PARENT, TRIAL


def outcome(game, role):
    run = json.loads((game/'practice.json').read_bytes())
    native, = json.loads((game/'gga_run_details.json').read_bytes())['per_game_results']
    assert run['notebook_sha256'] == (TRIAL if role == 'trial' else PARENT['notebook'])
    frames, moves, acknowledgments = records(game)
    assert len(moves) == run['steps'] == native['steps'] and native['seed'] == run['seed']
    assert native['status'] == 'ok'
    start = frames[min(frames)]
    camera = (game/'pictures'/(start+'.jpg')).read_bytes()
    assert sha256(camera).hexdigest() == start
    bounds = bay_bounds(camera)
    occupied = changes(game)
    routes = review(game,follow_respawns=True)['crossings']
    found = []
    for route in routes:
        path = route['trajectory']
        x = path[-1]['x']
        bay, = [i for i,(a,b) in enumerate(bounds,1) if a <= x < b]
        tick = round(route['confirmed']*20)
        witness = next((r for r in occupied if abs(r['frame']-tick) <= 2 and bay in r['bays']),None)
        found.append(dict(bay=bay, first_frame=path[0]['frame'], last_frame=path[-1]['frame'],
                          continuous_frames=len(path), landing_s=route['landing'], confirmation_s=route['confirmed'],
                          occupied_frame=witness['frame'] if witness else None))
    end = banners(game,frames)
    return dict(notebook=run['notebook_sha256'], date=run['practice_date'], salt=run['practice_seed_salt'],
                seed=run['seed'], seconds=run['game_s'], first_jpeg=start,
                turns=len(moves), expected_turns=round(run['minutes']*60*20)//4 - 1,
                missing_turns=run['decision_grid']['unobserved_points'], received_pictures=len(frames),
                drawn=native['picture_stats']['drawn'], acknowledged=sum(acknowledgments),
                expected_acknowledgments=len(acknowledgments), refused=run['refused'], dropped=run['dropped'],
                agent_errors=run['agent_errors'], input_timeouts=native['render_stats']['input_timeouts'],
                wall_limit_reached=run['wall_capped_s'],
                action_errors=native.get('action_errors'), gateway_score=native.get('score'),
                occupied_bays=occupied[-1]['bays'] if occupied else [], changes=occupied,
                routes=found, final_landing=final_landing(game,occupied), banners=end)


def pair(earlier, trial):
    parent_run = json.loads((earlier/'practice.json').read_bytes())
    trial_run = json.loads((trial/'practice.json').read_bytes())
    assert parent_run['notebook_sha256'] == PARENT['notebook']
    assert trial_run['notebook_sha256'] == TRIAL
    for key in ('seed', 'practice_date', 'practice_seed_salt', 'minutes', 'game'):
        assert parent_run[key] == trial_run[key], f'Paired games differ in {key}'
    a, controls_a, _ = records(earlier)
    b, controls_b, _ = records(trial)
    controls = shared(controls_a,controls_b)
    photos = shared(a,b)
    first = controls['first_changed']
    if first is not None:
        witness = dict(frame=first, seconds=first/20, release=controls_a[first], trial=controls_b[first],
                       release_jpeg=a[first], trial_jpeg=b[first])
    else:
        witness = None
    prefix = sorted(set(a) & set(b))
    if first is not None:
        prefix = [f for f in prefix if f <= first]
    return dict(inputs=controls, pictures=photos, first_difference=witness,
                prefix_pictures=len(prefix), matching_prefix_pictures=sum(a[f]==b[f] for f in prefix))


def winning_route(game, ending):
    from transfer_score import decode, marks
    assert ending['text'] == 'You Win!'
    frames, _, _ = records(game)
    def photo(n):
        data=(game/'pictures'/(frames[n]+'.jpg')).read_bytes()
        assert sha256(data).hexdigest()==frames[n]
        return data
    tick=ending['first_frame']
    assert frames[tick]==ending['first_camera_sha256'] and frames[tick+1]==ending['next_camera_sha256']
    bounds=bay_bounds(photo(min(frames)))
    def bays(n):
        mask,_=decode(photo(n))
        return {i for x,y,_ in marks(mask) if abs(y-34)<=6 for i,(a,b) in enumerate(bounds,1) if a<=x<b}
    before=bays(tick-4)
    after=bays(tick)
    assert len(before)==4 and len(after)==5 and bays(tick+1)==after
    bay,=after-before
    left,right=bounds[bay-1]
    paths=review(game,follow_respawns=True,winning_landing=(tick,left,right))['crossings']
    arrivals=[r for r in paths if r['new_frog'] is None and r['confirmed']==tick/20]
    result=dict(bay=bay, first_win_frame=tick, continuous_path=bool(arrivals))
    if arrivals:
        route,=arrivals
        path=route['trajectory']
        result.update(first_frame=path[0]['frame'],last_frame=path[-1]['frame'],
                      continuous_frames=len(path), landing_s=route['landing'],
                      visited_rows=sorted({f['row'] for f in path if f['row'] is not None}))
    return result


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('mode',choices=('release','trial','pair','winning-route'))
    cli.add_argument('game',type=Path)
    cli.add_argument('output',type=Path)
    cli.add_argument('--other',type=Path)
    args = cli.parse_args()
    if args.mode == 'pair' and not args.other:
        cli.error('pair needs the other game')
    if args.mode=='winning-route':
        if not args.other: cli.error('winning-route needs the optical terminal report via --other')
        value=winning_route(args.game,json.loads(args.other.read_bytes())['trial'])
    elif args.mode=='pair':
        value=pair(args.game,args.other)
    else:
        value=outcome(args.game,args.mode)
    args.output.write_text(json.dumps(value,indent=2,allow_nan=False)+'\n')
