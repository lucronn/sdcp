"""Check the two native notebooks, their timing samples and recorded March score."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
from statistics import median
import sys

HERE=Path(__file__).resolve().parent
PUZZLE=HERE.parent
sys.path.insert(0,str(PUZZLE/'contest'))
from measure import lines, matching, read, recording, timing, timeline
from records import photo, closing_crop, save


def summarize(root):
    native=read(root/'cpu.json')
    assert (native['os'],native['machine'])==('Linux','x86_64')
    assert read(root/'package.json')==read(HERE/'package.json')
    ids=read(HERE/'builds.json')
    seed=read(PUZZLE/'turns/courses.json')['march']
    cfg=dict(game='rotation',day=seed['day'],salt=seed['salt'],seconds=30)
    players={}
    for role in ('release','trial'):
        folder=root/role
        _,frames=timeline(folder)
        key=frames[max(frames)]
        crop=sha256(closing_crop(photo(folder/'pictures',key)).tobytes()).hexdigest()
        printed=read(PUZZLE/'score-labels.json')[crop]
        data,inputs,pictures=recording(folder,cfg,ids[role],{key:printed})
        assert data['clean'] and data['clock']
        data['timings']=timing(folder,lines(folder/'turns.jsonl'))
        players[role]=(data,inputs,pictures)
    report={}
    for host,experiment in (('mac',read(HERE/'mac-cpu.json')),('ubuntu',native)):
        assert experiment['notebooks']==ids
        report[host]={}
        for course,record in experiment['courses'].items():
            assert len(record['passes'])==8 and set(record['audits'])==set(ids)
            typical={}
            for role in ids:
                rows=[sample[role] for sample in record['passes']]
                assert [list(sample)[0] for sample in record['passes']]==['release','trial']*4
                assert all(0<row['first_ns']<row['total_ns'] and row['decisions']==149 and not row['different'] for row in rows)
                assert not record['audits'][role]['different']
                typical[role]=dict(episode_ms=round(median(row['total_ns'] for row in rows)/1e6,3),
                                   first_ms=round(median(row['first_ns'] for row in rows)/1e6,3))
                counts=read(HERE/('image-calls-'+role+'.json'))[course]
                assert counts['flight_route']==record['audits'][role]['flight_scans']
                assert (counts['flight_image_reader'],counts['thumbnail_requests'])==(0,149)
            assert typical==record['medians']
            change=round(100*(1-typical['trial']['episode_ms']/typical['release']['episode_ms']),2)
            passed=change>=25 and record['audits']['trial']['flight_scans']==0
            assert (change,passed)==(record['cpu_saving_pct'],record['passed'])
            report[host][course]=dict(medians=typical,cpu_saving_pct=change,passed=passed)
    original,trial=players['release'],players['trial']
    return dict(cpu=report,players={r:p[0] for r,p in players.items()},controls=matching(original[1],trial[1]),
                pictures=matching(original[2],trial[2]),qualified=all(r['passed'] for r in report['ubuntu'].values()))


if __name__=='__main__':
    cli=ArgumentParser(description=__doc__)
    cli.add_argument('directory',type=Path)
    cli.add_argument('--check',action='store_true')
    args=cli.parse_args()
    data=summarize(args.directory.resolve())
    if args.check:
        assert data==read(HERE/'results.json')
    else:
        save(HERE/'results.json',data)
    print(data['cpu'],data['controls'],data['pictures'],data['qualified'])
