"""Archive the original camera, organizer receipts and both ends of the timing trace."""
from pathlib import Path
import argparse
import subprocess

from play import ORDER


def archive(root, dest):
    names = [f'games/{i:02}-{course}-{role}' for i,(course,role) in enumerate(ORDER,1)]
    files = []
    for name in ['diagnostic-canvas', *names]:
        files.extend(f'{name}/{file}' for file in (
            'pictures', 'pictures.json', 'turns.jsonl', 'practice.json', 'decision-timings.jsonl',
            'notebook/agent-timings.jsonl', 'notebook/listening.json', 'gga_run_details.json', 'submission.parquet'))
        if name.startswith('games/'):
            files.append(name + '.status.json')
    partial=root/'interrupted'
    if partial.is_dir():
        files.append('interrupted/partial.json')
        for directory in sorted(path for path in partial.iterdir() if path.is_dir()):
            for name in ('opening','turns.jsonl','notebook/listening.json','notebook/agent-timings.jsonl'):
                path=directory/name
                if path.exists():
                    files.append(str(path.relative_to(root)))
    subprocess.run(['tar','--zstd','-cf',dest.resolve(),'-C',root.resolve(),*files],check=True)


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('root',type=Path)
    cli.add_argument('output',type=Path)
    a=cli.parse_args()
    archive(a.root,a.output)
