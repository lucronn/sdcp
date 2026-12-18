"""Recalculate the two race traces and compare archived stock and replay requests."""
from argparse import ArgumentParser
from collections import Counter
from copy import deepcopy
import gzip
from hashlib import sha256
import json
from pathlib import Path
import re
from statistics import median
import sys
import tarfile
from tempfile import TemporaryDirectory
sys.dont_write_bytecode = True

FIELDS = {'image','elapsed_s','info','frames','held','program_left_s','last_action','frame','program','history'}


def read(path):
    return json.loads(gzip.decompress(path.read_bytes()))


def read_wires(path):
    wires = {}
    with tarfile.open(path) as archive:
        for entry in archive:
            assert entry.isfile() and re.fullmatch(r'[1-9][0-9]*\.pb',entry.name)
            frame = int(entry.name[:-3])
            assert frame not in wires
            wires[frame] = archive.extractfile(entry).read()
    return wires


def partition(request, axis):
    rows = request['fields']
    assert [r[0] for r in rows] == request['order']+['observation','tools']
    assert set(request['order']) == FIELDS and len(request['order']) == len(FIELDS)
    start,end = request['start'][axis],request['end'][axis]
    observation_start,observation_end = [v[axis] for v in rows[-2][1:]]
    tools_start,tools_end = [v[axis] for v in rows[-1][1:]]
    segments = []
    def add(name,a,b):
        assert type(a) is int and type(b) is int and 0<=a<=b
        if segments:
            assert a==segments[-1][2]
        segments.append((name,a,b))
    add('request construction',start,observation_start)
    cursor = observation_start
    for name,left,right in rows[:-2]:
        a,b = left[axis],right[axis]
        add('observation construction',cursor,a)
        add(name,a,b)
        cursor=b
    add('observation construction',cursor,observation_end)
    add('request construction',observation_end,tools_start)
    add('tools',tools_start,tools_end)
    add('request construction',tools_end,end)
    assert sum(b-a for _,a,b in segments)==end-start
    return segments


def trace(data):
    receipt = data['receipt']
    turns,agent,requests = data['turns'],data['agent'],data['requests']
    assert receipt['game']=='off_line' and receipt['game_s']==60
    assert not any(receipt[k] for k in ('agent_errors','refused','dropped','wall_capped_s'))
    assert receipt['steps']==len(turns)==len(agent)==len(requests)>0
    assert all(r[0] in (0,1,2) and all(r[1][i]<=r[2][i] for i in (0,1)) for r in data['collections'])
    assert all(a[2][i]<=b[1][i] for a,b in zip(data['collections'],data['collections'][1:]) for i in (0,1))
    schedule=set(range(4,1200,4))
    frames=[r['frame'] for r in requests]
    assert frames==sorted(set(frames)) and set(frames)<=schedule
    rows=[]
    for index,(t,a,r) in enumerate(zip(turns,agent,requests,strict=True)):
        assert t['frame']==a['frame']==r['frame'] and t['seconds']==a['seconds']==r['seconds']
        assert t['image_sha256']==r['image_sha256'] and t['image_bytes']==r['image_bytes']>0
        assert a['ok'] and a['relay_ms']==t['relay_ms'] and r['frames_bytes']>=0 and r['history_bytes']>=0
        assert r['end'][0]-r['start'][0]<=(t['relay_ms']+.001)*1e6
        sample={'frame':r['frame'],'agent_wall_ns':a['agent_wall_ns'],'exchange_ms':t['relay_ms']}
        if index+1<len(turns):
            following=turns[index+1]
            ack=following['previous']
            assert ack['ok'] and not ack['error'] and ack['tool']==t['tool'] and ack['frame']==following['frame']
            sample['missing_after']=list(range(r['frame']+4,following['frame'],4))
            sample['next_receipt']=ack
        for axis,unit in enumerate(('wall','cpu')):
            pieces=partition(r,axis)
            by_field=Counter()
            collection=Counter()
            for name,left,right in pieces:
                by_field[name]+=right-left
                for _,start,stop in data['collections']:
                    collection[name]+=max(0,min(right,stop[axis])-max(left,start[axis]))
            assert all(0<=n<=by_field[k] for k,n in collection.items())
            sample[unit]=dict(by_field)
            sample['gc_'+unit]={k:n for k,n in collection.items() if n}
        rows.append(sample)
    return rows,sorted(schedule-set(frames))


def builder_stats(timing, wires, source, data):
    assert timing['source']=={n:sha256((source/n).read_bytes()).hexdigest() for n in ('builder.py','benchmark.py')}
    controls=timing['controls']
    assert len(controls)==len({c[0] for c in controls})==13
    assert controls[0][1]==controls[1][1]==controls[-1][1]==controls[-2][1]
    assert len(set(c[1] for c in controls[2:7]))==5
    frames=sorted(wires)
    requests=data['requests']
    longest=max(requests,key=lambda r:r['end'][0]-r['start'][0])
    assert set(frames)=={r['frame'] for r in requests[::20]}|{longest['frame']}
    assert timing['images']=={str(r['frame']):r['image_sha256'] for r in requests if r['frame'] in wires}
    assert set(map(int,timing['catalogs']))==set(frames)
    values={'reuse':[],'stock':[]}; cold={'reuse':[],'stock':[]}
    assert len(timing['samples'])==9
    for i,repeat in enumerate(timing['samples']):
        assert list(repeat)==(['stock','reuse'] if i%2==0 else ['reuse','stock'])
        for name,run in repeat.items():
            assert [r[0] for r in run]==frames
            for j,(frame,cpu,digest) in enumerate(run):
                assert type(cpu) is int and cpu>0 and digest==sha256(wires[frame]).hexdigest()
                (values if j else cold)[name].append(cpu)
    summarize=lambda values:{name:{'median_ns':median(v),'total_ns':sum(v),'n':len(v)} for name,v in values.items()}
    warm=summarize(values)
    return dict(messages=len(frames),catalogs=len(set(timing['catalogs'].values())),transitions=len(controls),
                paired_repetitions=9,warm=warm,cold=summarize(cold),material=all(
                    warm['reuse'][k]<=.8*warm['stock'][k] for k in ('median_ns','total_ns')))


def original_check(official,wires,timing):
    sys.path.insert(0,str(official))
    from benchmark import controls,opened,wire
    from builder import RequestBuilder,stock,serialization
    with TemporaryDirectory() as tmp:
        cache=RequestBuilder()
        for j,(frame,original) in enumerate(sorted(wires.items())):
            path=Path(tmp)/f'{frame}.pb.gz'
            path.write_bytes(gzip.compress(original))
            raw,obs,tools=opened(path)
            assert raw==wire(stock(obs,tools))==wire(cache.build(obs,tools))
            assert sha256(obs['image']).hexdigest()==timing['images'][str(frame)]
            assert sha256(wire(serialization.serialize(tools))).hexdigest()==timing['catalogs'][str(frame)]
            if j==0:assert controls(obs,tools)==timing['controls']


def evaluate(source,official=None):
    results={}
    runtime_modules=[]
    for host in ('mac','linux'):
        data=read(source/(host+'-fields.json.gz'))
        assert data['host']==host
        runtime_modules.append(data['runtime']['modules'])
        if official:
            for name,digest in data['runtime']['modules'].items():
                module=official.joinpath(*name.split('.')).with_suffix('.py')
                assert sha256(module.read_bytes()).hexdigest()==digest
        timing=read(source/(host+'-replay.json.gz'))
        wires=read_wires(source/(host+'-messages.tar.gz'))
        rows,missing=trace(data)
        for failure in ('field','receipt','clock','picture'):
            bad=deepcopy(data)
            if failure=='field':bad['requests'][0]['fields'].pop(1)
            if failure=='receipt':bad['turns'].pop()
            if failure=='clock':bad['requests'][0]['start'][0]=bad['requests'][0]['end'][0]+1
            if failure=='picture':bad['requests'][0]['image_sha256']='different'
            try:trace(bad)
            except (ValueError,AssertionError):pass
            else:raise ValueError('Accepted '+failure)
        if official:original_check(official,wires,timing)
        by_total=lambda row:sum(row['wall'].values())
        results[host]=dict(notebook=data['receipt']['notebook_sha256'],decisions=len(rows),missing=missing,
                           fields_median_ns={key:median(r['wall'][key] for r in rows) for key in rows[0]['wall']},
                           preparation_median_ns=median(map(by_total,rows)),slowest=max(rows,key=by_total),
                           before_missing=[r for r in rows if r.get('missing_after')],
                           gc_in_preparation=sum(bool(r['gc_wall']) for r in rows),
                           replay=builder_stats(timing,wires,source,data))
    assert results['mac']['notebook']==results['linux']['notebook']
    assert runtime_modules[0]==runtime_modules[1]
    from live_check import check_live_cases
    for host,comparison in check_live_cases(source).items():
        assert comparison['runs']['stock']['notebook']==results[host]['notebook']
        results[host]['practice_comparison']=comparison
    return results


if __name__=='__main__':
    parser=ArgumentParser(description=__doc__)
    parser.add_argument('--official',type=Path)
    parser.add_argument('--write',action='store_true')
    opts=parser.parse_args()
    root=Path(__file__).resolve().parent
    result=evaluate(root,opts.official)
    dest=root/'results.json'
    if opts.write:dest.write_text(json.dumps(result,indent=2)+'\n')
    else:assert result==json.loads(dest.read_text())
    print({k:(v['decisions'],v['missing'],v['replay']['material']) for k,v in result.items()})
