"""Compare frozen drivers on fresh races, then apply the registered short-race criteria."""
from argparse import ArgumentParser
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import subprocess
import sys

from run import HERE, BENCH, ORDER, SEEDS, SOURCE, read


def replay(race, sources, role, other=False):
    command = [sys.executable, HERE/'observe.py', race, sources/role, sources/'kit', role]
    if other:
        command.append('--on-other')
    return json.loads(subprocess.check_output(command))


def first_change(original, alternate):
    for left, right in zip(original, alternate, strict=True):
        assert left['frame'] == right['frame']
        if left['choice'] != right['choice']:
            return dict(frame=left['frame'], release=left['choice'], trial=right['choice'],
                        release_image=left['image'], trial_image=right['image'])
    return None


def live_inputs(races, road, change):
    if change is None:
        return None
    logs=[(races/(road+'-'+role)/'packets.jsonl').read_bytes().splitlines() for role in ('release','trial')]
    compared=('info','image','frames','history','held','program_left_s','program','elapsed_s','frame')
    identical=True
    for a,b in zip(*logs,strict=True):
        left,right=json.loads(a),json.loads(b)
        identical=identical and all(left[k]==right[k] for k in compared)
        if left['frame']==change['frame']:
            return dict(camera_and_queued_controls_matched_through_change=identical,
                        release_request=left['request_sha256'],trial_request=right['request_sha256'])
    raise ValueError('Changed frame missing from participant recording')


def active_ranges(choices):
    ranges = []
    for row in choices:
        if row['until'] is None:
            continue
        if ranges and row['frame'] == ranges[-1][1] + 4:
            ranges[-1][1] = row['frame']
        else:
            ranges.append([row['frame'],row['frame']])
    return ranges


def detour(window):
    frames = {int(k): v for k,v in window.items()}
    purple = [t for t,row in frames.items() if row['stripe']=='purple']
    back = next((t for t in range(purple[0]+1,377) if frames[t]['stripe']=='green'),None) if purple else None
    return dict(first_purple=purple[0] if purple else None,first_back=back,purple_frames=len(purple),
                filled_rows_at_17s=frames[340].get('filled_rows'),
                filled_rows_at_first_change=frames[352].get('filled_rows'),
                filled_rows_on_return=frames[back].get('filled_rows') if back else None,
                score_at_17s=frames[340]['score'],score_at_18_8s=frames[376]['score'])


def measure(races, sources):
    host = read(races/'host.json')
    pins = read(BENCH/'submission-output/public-roster/hosted-linux/inputs.json')
    assert (host['system'],host['arch'],host['files'],host['kit']) == ('Linux','x86_64',len(pins['files']),pins['commit'])
    assert host['source']==SOURCE and host['builds']==read(HERE/'builds.json')
    schedule = host['schedule']
    assert [(r['road'],r['role']) for r in schedule] == ORDER
    assert all(r['start'] < r['end'] for r in schedule)
    assert all(x['end'] <= y['start'] for x,y in zip(schedule,schedule[1:]))
    for role, count in [('release',550),('trial',554)]:
        log = (races/(role+'-tests.log')).read_text()
        assert f'Ran {count} tests' in log and log.rstrip().endswith('OK') and 'skipped' not in log
    with ThreadPoolExecutor(max_workers=3) as pool:
        live = {(road,role):pool.submit(replay,races/(road+'-'+role),sources,role) for road,role in ORDER}
        other = {road:pool.submit(replay,races/(road+'-release'),sources,'trial',True) for road in SEEDS}
    pairs = {}
    for road,seed in SEEDS.items():
        release,trial = [live[road,role].result() for role in ('release','trial')]
        alternate = other[road].result()
        assert release['course']==trial['course']==(seed or 'stock')
        assert release['gateway_seed']==trial['gateway_seed']==3987577535
        recordings=[read(races/(road+'-'+role)/'practice.json') for role in ('release','trial')]
        assert recordings[0].get('practice_racing_layout')==recordings[1].get('practice_racing_layout')
        assert all(row['practice_date']=='2026-07-23' for row in recordings)
        release_choices,trial_choices = release.pop('choices'),trial.pop('choices')
        release_window,trial_window = release.pop('window'),trial.pop('window')
        pair = dict(release=release,trial=trial,score_delta=trial['final']-release['final'],
                    purple_delta=trial['counts'].get('purple',0)-release['counts'].get('purple',0),
                    return_windows=active_ranges(trial_choices),
                    same_request_changed=len(release_choices)-alternate['matches'],
                    first_same_request_change=first_change(release_choices,alternate['choices']),
                    first_live_change=first_change(release_choices,trial_choices))
        pair['live_inputs']=live_inputs(races,road,pair['first_live_change'])
        if road=='a':
            pair['at_refill'] = dict(release=detour(release_window),trial=detour(trial_window))
        pairs[road]=pair
    clean=all(run['complete'] and run['turns']==run['matched']==149 and run['native_frames']==596 and
              not run['counts'].get('unknown',0) for pair in pairs.values() for run in [pair['release'],pair['trial']])
    gates=dict(complete_races=clean,release_repeated=pairs['a']['release']['final']==156 and pairs['stock']['release']['final']==169,
               improved_a=pairs['a']['score_delta']>0,fresh_total_holds=pairs['c']['score_delta']+pairs['d']['score_delta']>=0,
               stock_holds=pairs['stock']['score_delta']>=0,fewer_purple=sum(p['purple_delta'] for p in pairs.values())<0,
               no_extra_game_over=all(p['trial']['game_overs']<=p['release']['game_overs'] for p in pairs.values()))
    return dict(capture=host['github_run'],roads=pairs,gates=gates,qualifies_for_longer=all(gates.values()))


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    for name in ('races','sources','output'):
        parser.add_argument(name,type=Path)
    a = parser.parse_args()
    result=measure(a.races.resolve(),a.sources.resolve())
    a.output.write_text(json.dumps(result,indent=2)+'\n')
    print(result['gates'])
