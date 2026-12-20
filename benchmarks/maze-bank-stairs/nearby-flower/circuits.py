"""Exercise the revised notebook on the ordinary four-game Linux circuit in both modes."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys

from play import AGENT, TRIAL

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent/'qualification'))


def play_circuits(project, official, book, work):
    from run import run_job
    work.mkdir(exist_ok=True, parents=True)
    for tag in ('profiled', 'ordinary'):
        run_job(project, official, work, 'linux', tag, 'candidate', {'candidate': book},
                profiled=tag=='profiled', expected_notebook=TRIAL)


def late_turn(picture):
    from check import IDS, prior, read_picture
    frame = 512
    digest = sha256(picture.read_bytes()).hexdigest()
    board, hud = read_picture(picture)
    player, stairs = board.index('@'), board.index('>')
    distance = abs(player%30 - stairs%30) + abs(player//30 - stairs//30)
    runs = {}
    for name, folder, identity in [('revised',HERE/'linux',TRIAL),
                                   ('earlier',HERE.parent/'qualification/linux',IDS['candidate'])]:
        timings = {}
        for tag in ('profiled','ordinary'):
            _, turns, files = prior['measured'](folder,tag,identity)
            rows = turns['blarglike']
            row = rows[frame]
            assert row['image_sha256'] == digest and row['hud'] == hud
            assert (row['tool'],row['params']) == ('press_key',{'key':'ArrowRight'})
            following = next(f for f in rows if f>frame)
            reply = rows[following]['previous']
            assert reply['ok'] and reply['tool'] == row['tool']
            timings[tag] = dict(relay_ms=row['relay_ms'],next_frame=following)
            if tag == 'profiled':
                samples = map(json.loads,files['games/blarglike/decision-timings.jsonl'].splitlines())
                sample = next(r for r in samples if r['frame']==frame)
                timings[tag]['intervals_ms'] = prior['clock_parts_ms'](row,sample)
                timings[tag]['participant_cpu_ms'] = round(sample['agent_thread_cpu_ns']/1e6,3)
        runs[name] = timings
    return dict(frame=frame, picture=digest, hud=hud, player=player, stairs=stairs,
                cardinal_distance_to_stairs=distance, key='ArrowRight', runs=runs)


def check(picture):
    from check import IDS, prior
    baseline, _ = prior['circuit'](prior['ROTATION']/'linux-trial.tar.xz', IDS['parent'])
    identities = dict(IDS, candidate=TRIAL, candidate_agent=AGENT)
    folder = HERE/'linux'
    results = {}
    jobs = []
    for tag in ('profiled', 'ordinary'):
        jobs.append(json.loads((folder/(tag+'.job.json')).read_bytes()))
        assert jobs[-1]['notebook'] == TRIAL and jobs[-1]['host'] == 'linux'
        results[tag], _ = prior['ordinary_mode'](folder, tag, identities, baseline)
    assert jobs[0]['end_ns'] <= jobs[1]['start_ns']
    return dict(modes=results, late_turn=late_turn(picture))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    cmds = parser.add_subparsers(dest='cmd', required=True)
    run = cmds.add_parser('play')
    for name in ('project','official','book','work'):
        run.add_argument(name,type=Path)
    verify = cmds.add_parser('check')
    verify.add_argument('--picture',type=Path,default=HERE.parents[1]/'maze-intercept-exit/linux-frame-512.jpg')
    args = vars(parser.parse_args())
    if args.pop('cmd') == 'play':
        play_circuits(**args)
    else:
        print(json.dumps(check(**args),indent=2))
