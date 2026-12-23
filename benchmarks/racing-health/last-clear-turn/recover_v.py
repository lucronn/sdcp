"""Reconcile the two original road V captures after the hosted opening audit failed."""
import argparse
from pathlib import Path
import sys

from study import COURSES, HERE, build, read
from pair import camera_opening, save
sys.path.insert(0, str(HERE))
from verify import restore, run


def recover(folder, players):
    job = read(HERE/'v-job.json')
    assert job['id'] == 158389014887 and job['run_id'] == 51275125660
    assert job['conclusion'] == 'failure' and job['labels'] == ['ubuntu-24.04']
    log = '\n'.join(job['log_excerpts'])
    assert 'Image: ubuntu-24.04' in log and '/x64' in log
    assert "layout=practice['racing_opening']['layout_sha256']" in log
    assert "'NoneType' object is not subscriptable" in log and "'v', '--audit', 'trial'" in log
    for role in ('release','trial','kit'):
        path = folder/role
        if not path.exists():
            path.symlink_to(players/role, target_is_directory=True)
    sys.path[:0] = [str(players/'release'), str(players/'kit')]
    openings = {}
    audits = {}
    for role in ('trial','release'):
        race = folder/('v-'+role)
        receipt = read(race/'practice.json')
        assert receipt['racing_opening'] is None
        assert receipt['practice_racing_layout']['seed'] == COURSES['v'][0]
        assert receipt['game_s'] == 120 and receipt['agent_errors'] == 0
        assert '[GGA Gateway] Evaluation complete' in (folder/('v-'+role+'.log')).read_text()
        openings[role] = camera_opening(race, receipt)
        run(HERE/'study.py',folder,'v','--audit',role)
        audits[role] = read(folder/(role+'-audit.json'))
        assert audits[role]['complete'] and audits[role]['matched'] == audits[role]['turns'] == 599
        assert audits[role]['layout'] == openings[role]['layout_sha256']
    assert openings['release'] == openings['trial']
    # The hosted traceback entered the first audit. capture() only gets there after both games finish.
    first = COURSES['v'][2]
    assert first == 'trial'
    host = dict(os='Linux',machine='x86_64',order=[first,'release'],run=str(job['run_id']),
                stage=read(folder/'stage.json'),original_conclusion=job['conclusion'],source=job['html_url'])
    save(folder/'recovered-host.json',host)
    return dict(host=host,opening=openings['release'],audits=audits)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root',type=Path)
    parser.add_argument('--existing-players',type=Path)
    parser.add_argument('--record',action='store_true')
    args = parser.parse_args()
    root = args.root.resolve()
    if args.existing_players:
        folder = root
        players = args.existing_players.resolve()
    else:
        root.mkdir()
        players = root/'players'
        build(players)
        restore(root,'v',read(HERE/'archives.json')['v'])
        folder = root/'v'
    data = recover(folder,players)
    if args.record:
        save(HERE/'v-recovery.json',data)
    else:
        assert data == read(HERE/'v-recovery.json')
    print('Road V verified from the original recordings.', flush=True)
