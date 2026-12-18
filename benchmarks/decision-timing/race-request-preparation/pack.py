"""Keep original race requests, clocks and action receipts together."""
import gzip
from hashlib import sha256
import io
import json
from pathlib import Path
import sys
import tarfile


def lines(path):
    return [json.loads(s) for s in path.read_text().splitlines()]


def gz(path):
    return json.loads(gzip.decompress(path.read_bytes()))


def main(run, destination, host):
    fields = run.with_name(run.name+'-fields')
    result = json.loads((run/'practice.json').read_text())
    assert result['game']=='off_line' and result['game_s']==60
    keep = ('game','game_s','steps','seed','agent_errors','dropped','refused','wall_capped_s',
            'notebook_sha256','source_sha256','rendering','gateway_row','gateway_reading',
            'practice_score','racing')
    receipt = {k:result[k] for k in keep if k in result}
    assert receipt['notebook_sha256']==json.loads((run/'notebook/listening.json').read_text())['notebook_sha256']
    source = (run/'notebook/agent.py').read_bytes()
    assert receipt['source_sha256']==sha256(source).hexdigest()
    turn_keys = ('frame','seconds','image_sha256','image_bytes','tool','params','previous','relay_ms')
    turns = [{k:r[k] for k in turn_keys} for r in lines(run/'turns.jsonl')]
    data = dict(host=host, receipt=receipt, turns=turns, agent=lines(run/'decision-timings.jsonl'),
                requests=gz(fields/'requests.json.gz'), collections=gz(fields/'collections.json.gz'),
                runtime=json.loads((fields/'runtime.json').read_text()))
    destination.mkdir(exist_ok=True,parents=True)
    with tarfile.open(destination/(host+'-messages.tar.gz'),'w:gz',compresslevel=5) as archive:
        for p in sorted(fields.glob('*.pb.gz')):
            raw = gzip.decompress(p.read_bytes())
            name = p.name.removesuffix('.gz')
            entry = tarfile.TarInfo(name)
            entry.size = len(raw)
            archive.addfile(entry,io.BytesIO(raw))
    (destination/(host+'-fields.json.gz')).write_bytes(gzip.compress(json.dumps(data,separators=(',',':')).encode(),mtime=0))
    print(host,len(turns),'decisions;',len(list(fields.glob('*.pb.gz'))),'retained messages')

if __name__=='__main__':
    main(Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3])
