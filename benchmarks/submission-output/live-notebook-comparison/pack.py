"""Collect native timing/turn receipts and the original pictures used in the film."""
from pathlib import Path
import sys
import tarfile


def pack(root, host, target):
    with tarfile.open(target, 'w:gz', compresslevel=1) as archive:
        def add(file):
            if file.is_file():
                archive.add(file, arcname=file.relative_to(root).as_posix(), recursive=False)
        for file in sorted(root.glob(host+'-*')):
            if file.is_file():
                if file.suffix == '.json':
                    add(file)
                continue
            for pattern in ['*.json','*.jsonl','*.parquet','*.jpg','notebook/listening.json',
                            'comparison/listening.json','comparison/comparison.json',
                            'comparison/turns.jsonl','comparison/difference.jpg']:
                for entry in sorted(file.glob(pattern)):
                    add(entry)
            if file.name == host+'-maze-paired':
                for i in range(15,45):
                    add(file/'opening'/('%05d.jpg' % (4*(i+1))))
        add(root/'staged/stage.json')


if __name__ == '__main__':
    pack(Path(sys.argv[1]),sys.argv[2],Path(sys.argv[3]))
