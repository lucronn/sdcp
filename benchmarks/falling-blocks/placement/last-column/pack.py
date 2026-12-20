"""Pack original organizer records and the source fingerprints of the notebook that served them."""
import argparse
from hashlib import sha256
import io
import json
from pathlib import Path
import tarfile
from tempfile import TemporaryDirectory


def pack(folder, archive):
    report = json.loads((folder/'practice.json').read_bytes())
    source = folder/'notebook'
    served = {'notebook': report['notebook_sha256']}
    for module in ('falling_blocks','agent','growing_trail'):
        served[module] = sha256((source/(module+'.py')).read_bytes()).hexdigest()
    assert served['agent'] == report['source_sha256']
    with TemporaryDirectory(dir=archive.parent) as work:
        staged = Path(work)/'capture.tar.xz'
        with tarfile.open(staged, 'w:xz', preset=3) as out:
            for name in ('practice.json','submission.parquet','gga_run_details.json','pictures.json','turns.jsonl'):
                out.add(folder/name, name, recursive=False)
            data = (json.dumps(served,indent=2)+'\n').encode()
            entry = tarfile.TarInfo('served.json')
            entry.size = len(data)
            out.addfile(entry,io.BytesIO(data))
            seen = set()
            for record in json.loads((folder/'pictures.json').read_bytes()):
                for _, digest in record['recent']:
                    if digest not in seen:
                        p = folder/'pictures'/(digest+'.jpg')
                        assert sha256(p.read_bytes()).hexdigest() == digest
                        out.add(p,'pictures/'+p.name,recursive=False)
                        seen.add(digest)
        staged.replace(archive)


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('folder',type=Path)
    p.add_argument('archive',type=Path)
    args=p.parse_args()
    pack(args.folder,args.archive)
