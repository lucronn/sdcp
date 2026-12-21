"""Compare the notebooks on five earlier maze records and read fresh games where a reply preceded the old high."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import sys
import tarfile
from tempfile import TemporaryDirectory

from measure import HERE,compare,read,score,unpack,write

OLDER=HERE.parents[2]/'maze-bank-stairs/nearby-flower/exact-reader/independent/exit-reserve/short-rescue'
RECORDS=OLDER/'three-move-detour/food-value'
DAYS={'april-11-priced':'2026-04-11','june-08-priced':'2026-06-08','june-19-candidate':'2026-06-19',
      'december-11-candidate':'2026-12-11','december-holdout-candidate':'2026-12-21'}


def old_score(root):
    from dungeon_movement import pictured_hud
    receipt=read(root/'practice.json')
    assert receipt['game_s']==600 and receipt['steps']==2999
    assert not any(receipt[k] for k in ('agent_errors','dropped','refused','wall_capped_s'))
    rows=list(map(json.loads,(root/'turns.jsonl').read_text().splitlines()))
    assert [r['frame'] for r in rows]==list(range(4,12000,4))
    peak=max((a['peak'] for a in receipt['maze_attempts'] if a['peak']),key=lambda r:r['score'])
    jpeg=(root/peak['image']).read_bytes()
    assert sha256(jpeg).hexdigest()==rows[peak['frame']//4-1]['image_sha256']==peak['sha256']
    assert pictured_hud(jpeg)=={k:peak[k] for k in ('score','floor','nutrients','battery')}
    return peak,rows


def outcomes(source):
    sys.path.insert(0,str(source.resolve()))
    src=read(HERE/'historical-replay.json')
    ids=read(HERE/'identity.json')
    scores={}
    with TemporaryDirectory() as tmp:
        for slot,day in DAYS.items():
            dest=Path(tmp)/slot
            unpack(RECORDS/(slot+'.tar.xz'),dest)
            peak,rows=old_score(dest)
            assert read(dest/'practice.json')['practice_date']==day
            installed,trial=(src[k][slot] for k in ('selected','candidate'))
            assert installed['notebook']==ids['selected'] and trial['notebook']==ids['candidate']
            assert installed['status']=='matched' and installed['matching_turns']==2999
            valid=[r['hud']['score'] for r in rows[:trial['matching_turns']] if r.get('maze_tiles') and r.get('hud')
                   and r['hud']['score']==r['hud']['nutrients']*r['hud']['floor']]
            old_high=peak['score']
            info=dict(date=day,installed_high=old_high,installed_matching_controls=2999,
                      trial_matching_controls=trial['matching_turns'],high_before_fork=max(valid))
            if max(valid)<old_high:
                live=Path(tmp)/day
                unpack(HERE/('retention-'+day+'.tar.xz'),live)
                game,fresh=score(live,ids['candidate'],day,600)
                cmp=compare(rows,fresh)
                assert cmp['first_different_control']==trial['frame'] and cmp['matching_prefix']==trial['matching_turns']
                info.update(trial_high=game['best_score'],actual_decisions=game['decisions'],
                            first_different_picture=cmp['first_different_picture'],score_preserved=game['best_score']>=old_high)
            else:
                info.update(score_preserved=True)
            scores[slot]=info
    return scores


def replay_sources(role,source,book,kit):
    ids=read(HERE/'identity.json')
    digest=sha256(book.read_bytes()).hexdigest()
    assert digest==ids[role]
    replay=run_path(str(OLDER/'qualification/partial-readings/replay.py'))
    agent=replay['LOAD_PLAYER'](book,kit,source)
    results={}
    for slot in DAYS:
        with replay['archived_inputs'](RECORDS/(slot+'.tar.xz'),RECORDS/'opening-images.tar.zst',
                extra_opening_images=[RECORDS/'holdout-opening-images.tar.zst',HERE/'other-opening-images.tar.xz'],
                optical_opening=True) as root:
            results[slot]=replay['replay_decisions'](agent,digest,root,kit,11996,optical_opening=True,measure_images=True)
    assert results==read(HERE/'historical-replay.json')[role]
    return [(k,v['matching_turns']) for k,v in results.items()]


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source',type=Path,required=True)
    parser.add_argument('--write',action='store_true')
    parser.add_argument('--replay',choices=['selected','candidate'])
    parser.add_argument('--notebook',type=Path)
    parser.add_argument('--kit',type=Path)
    args=parser.parse_args()
    if args.replay:
        print(replay_sources(args.replay,args.source.resolve(),args.notebook.resolve(),args.kit.resolve()))
    else:
        result=outcomes(args.source)
        if args.write:
            write(HERE/'retention.json',result)
        else:
            assert result==read(HERE/'retention.json')
        print([(k,v['installed_high'],v.get('trial_high'),v['score_preserved']) for k,v in result.items()])
