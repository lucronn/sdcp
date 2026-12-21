"""Score the four original runs, the font profiles and the full source suites."""
import json
import re
import tarfile
from hashlib import sha256
from pathlib import Path

from verify_live import check


def read(path):
    return json.loads(path.read_bytes())


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def verify_archive_positions(report, original):
    expected_names = {"parent-minimal", "candidate-minimal", "parent-ordinary", "candidate-ordinary"}
    assert set(report["profiles"]) == expected_names
    with tarfile.open(original) as bundle:
        assert digest(original) == "9488083532d004180e790e589b7760990f009f0133902555678ad1a574abd31a"
        labels = {r["jpeg"]: r for r in json.load(bundle.extractfile("boards.json"))}
        assert len(labels) == 32 and sum(row["reserved"] for row in labels.values()) == 8
        for key in labels:
            assert sha256(bundle.extractfile(key + ".jpg").read()).hexdigest() == key
    decisions = {}
    for name, profile in report["profiles"].items():
        rows = profile["rows"]
        assert len(rows) == len(labels) and {r["jpeg"] for r in rows} == set(labels)
        decisions[name] = {}
        for row in rows:
            expected = labels[row["jpeg"]]
            assert all(row[k] == expected[k] for k in ("host","seed","position","reserved"))
            observed = row["read"]
            state = "unread" if observed is None else "exact" if observed == expected["board"] else "incorrect"
            assert row["status"] == state, (name, row["jpeg"], state, row["status"])
            decisions[name][row["jpeg"]] = state
        assert all(profile[state] == list(decisions[name].values()).count(state)
                   for state in ("exact","unread","incorrect"))
    met=all(set(rows.values())=={"exact"} for rows in decisions.values())
    assert met==report["met_archive_criteria"]
    assert all(not any(report["profiles"][role+"-minimal"]["fonts"].values()) for role in ("parent","candidate"))
    return met

def qualify(original, study, old_live):
    ids=read(study/'frozen.json')
    suites={}
    for key,report in read(original/'suites.json').items():
        log=(original/report['log']).read_text()
        n=re.search(r'^Ran (\d+) tests in ',log,re.MULTILINE)
        suites[key]=dict(tests=int(n[1]),passed=report['exit_code']==0 and log.rstrip().endswith('OK'))
    archive=verify_archive_positions(read(original/'boards.json'), study/'original-boards.tar.gz')
    glyph=read(original/'glyphs.json')
    assert len(glyph['rows'])==glyph['matches']==90
    assert {(row['label'],row['size']) for row in glyph['rows']}=={(str(i),size) for i in range(1,16) for size in (12,14,16,18,22,40)}
    openings=read(original/'development-openings.json')
    opened={}
    for s,res in openings.items():
        side=int(s)
        first=read(old_live/f'candidate-{s}/result.json')
        lines=(old_live/f'candidate-{s}/turns.jsonl').read_bytes().splitlines()
        screen=json.loads(lines[0])
        assert res['jpeg']==screen['jpeg'] and res['original']==first['initial']==screen['board']
        opened[s]={}
        for name,profile in res['profiles'].items():
            values=[g for g in profile['grids'] if len(g['cells'])==side**2]
            exact=len(values)==1 and values[0]['cells']==res['original'] and values[0]['accepted']==res['original']
            action=profile['action'];legal=False
            if exact and action['tool']=='click':
                x=action['params']['x'];y=action['params']['y'];g=values[0];blank=res['original'].index(0)
                col=min(range(side),key=lambda i:abs(x-g['xs'][i])); row=min(range(side),key=lambda i:abs(y-g['ys'][i]))
                legal=abs(col-blank%side)+abs(row-blank//side)==1 and abs(x-g['xs'][col])<24 and abs(y-g['ys'][row])<24
            opened[s][name]=dict(exact=exact,legal_opening=legal)
    live=check(original/'live',ids)
    gates=dict(archive=archive,linux_suites=all(a['passed'] and a['tests']==ids['source_tests'] for a in suites.values()) and len(suites)==4,
               full_and_subset_rendering=glyph['matches']==90,development=all(opened[s]['candidate-'+p]['legal_opening'] for s in ('3','4') for p in ('minimal','ordinary')),
               added_size=ids['incumbent_extra_bytes']<=32768,games=live['met_fresh_criteria'])
    return dict(system=read(original/'system.json'),suites=suites,development=opened,games=live['games'],registered_checks=gates,qualified=all(gates.values()))
