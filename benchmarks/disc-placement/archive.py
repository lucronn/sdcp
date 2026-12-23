"""Archive the original cameras and gateway records used in the Reversi comparison."""
import argparse
from hashlib import file_digest
import json
from pathlib import Path
import subprocess
import tarfile


GROUPS={
    'development':('before','after'),
    'registered-transfer':('transfer-trial','transfer-release'),
    'full-window':('full-trial','full-release'),
    'toolbar-revision':('window-trial','window-cropped'),
}
FILES=('practice.json','pictures.json','turns.jsonl','gga_run_details.json','submission.parquet')
TAG='reversi-visible-board-study'


def pack(root,output,manifest, *, groups=GROUPS, tag=TAG):
    output.mkdir(exist_ok=True)
    data={}
    for name,folders in groups.items():
        archive=output/(name+'.tar.zst')
        with archive.open('wb') as raw, subprocess.Popen(['zstd','-q','-c'],stdin=subprocess.PIPE,stdout=raw) as zstd:
            with tarfile.open(fileobj=zstd.stdin,mode='w|') as tar:
                for folder in folders:
                    src=root/folder
                    for file in [*(src/p for p in FILES),*sorted((src/'pictures').glob('*.jpg'))]:
                        meta=tarfile.TarInfo(str(file.relative_to(root)))
                        meta.size=file.stat().st_size
                        with file.open('rb') as contents:
                            tar.addfile(meta,contents)
            zstd.stdin.close()
            if zstd.wait():
                raise RuntimeError('camera archive compression failed')
        with archive.open('rb') as raw:
            data[name]=dict(bytes=archive.stat().st_size,sha256=file_digest(raw,'sha256').hexdigest(),
                            url=f'https://github.com/lucronn/sdcp/releases/download/{tag}/{archive.name}')
    manifest.write_text(json.dumps(data,indent=2)+'\n')


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    for arg in ('root','output','manifest'):
        cli.add_argument(arg,type=Path)
    pack(**vars(cli.parse_args()))
