"""Call the frozen player strategies on boards already selected by the referee."""
from hashlib import sha256
import importlib.util
import json
from pathlib import Path
from statistics import median
import sys
from time import thread_time_ns

HERE = Path(__file__).resolve().parent


def load_strategy(source, digest, name):
    location = source/'column_game.py'
    if sha256(location.read_bytes()).hexdigest() != digest:
        raise ValueError('Wrong strategy: '+str(location))
    spec = importlib.util.spec_from_file_location(name,location)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def grade(boards, release, trial, ids=None):
    if ids is None:
        ids = json.loads((HERE/'players.json').read_bytes())
    policies = [load_strategy(p,ids[k+'_strategy'],k) for p,k in [(release,'released'),(trial,'trial')]]
    rows = []
    for i,case in enumerate(boards['cases']):
        ours, theirs = (sum(1 << (7*c+r) for c,col in enumerate(case['board'])
                            for r,v in enumerate(col) if v == side) for side in 'XO')
        scores = {int(k):v for k,v in case['scores'].items()}
        row = dict(index=i,holes=case['holes'],best=max(scores.values()))
        for j in (i%2, 1-i%2):
            start = thread_time_ns()
            col = policies[j].choose_column(ours,theirs)
            elapsed = thread_time_ns()-start
            assert col in scores
            row[['released','trial'][j]] = dict(column=col, value=scores[col], cpu_ms=round(elapsed/1e6,4))
        rows.append(row)
    result = dict(count=len(rows),rows=rows)
    for k in ('released','trial'):
        times = sorted(row[k]['cpu_ms'] for row in rows)
        result[k] = dict(optimal=sum(row[k]['value']==row['best'] for row in rows),
                         median_cpu_ms=median(times), max_cpu_ms=max(times))
    result['improved'] = [r['index'] for r in rows if r['trial']['value']>r['released']['value']]
    result['worse'] = [r['index'] for r in rows if r['trial']['value']<r['released']['value']]
    return result


if __name__=='__main__':
    cases, released, trial, output=map(Path,sys.argv[1:])
    report=grade(json.loads(cases.read_bytes()),released,trial)
    output.write_text(json.dumps(report,indent=2)+'\n')
    print({k:v for k,v in report.items() if k!='rows'})
