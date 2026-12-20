"""Pack the organizer receipts together with the two pictures that identify each layout."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import shutil


def collect(study, target, packer, slots):
    pack = run_path(str(packer))['pack']
    target.mkdir(parents=True,exist_ok=True)
    for slot in slots:
        raw = study / slot
        job = raw.with_name(slot+'.job.json')
        receipt = json.loads(job.read_bytes())
        practice = json.loads((raw/'practice.json').read_bytes())
        assert receipt['slot'] == slot and receipt['notebook'] == practice['notebook_sha256']
        extra = []
        if 'episodes' not in practice:
            opening = practice['opening_layout']
            assert opening['pictured_date'] == receipt['date']
            for frame,digest in zip(opening['frames'],opening['images'],strict=True):
                name = f'opening/{frame:05}.jpg'
                assert sha256((raw/name).read_bytes()).hexdigest() == digest
                extra.append(name)
        archive = target / (slot+'.tar.xz')
        if archive.exists():
            raise FileExistsError(archive)
        temporary = archive.with_suffix('.partial')
        try:
            pack(raw,temporary,timings=slot=='profiled',extra_files=extra)
            temporary.rename(archive)
        finally:
            temporary.unlink(missing_ok=True)
        shutil.copy2(job,target/job.name)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('study','target','packer'):
        parser.add_argument(name,type=Path)
    parser.add_argument('slots',nargs='+')
    args=parser.parse_args()
    collect(args.study,args.target,args.packer,args.slots)
