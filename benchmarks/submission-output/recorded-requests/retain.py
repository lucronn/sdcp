"""Archive the native short-run receipts and both portable camera streams."""
import argparse
from pathlib import Path
import subprocess
import tarfile


def retain(root, output):
    entries = sorted(p for p in (root / 'portable').rglob('*') if p.is_file())
    for role in ('maze-live', 'maze-earlier-live', 'maze-capture', 'board-live', 'board-earlier-live', 'board-capture'):
        entries.extend(root / role / name for name in ('practice.json', 'turns.jsonl', 'gga_run_details.json', 'submission.parquet'))
    for role in ('maze-replay-1', 'maze-replay-2', 'board-replay', 'board-replay-self', 'compact-maze-replay', 'compact-board-replay'):
        entries.extend(root / role / name for name in ('comparison.json', 'turns.jsonl'))
        picture = root / role / 'difference.jpg'
        if picture.exists():
            entries.append(picture)
    entries.extend(sorted(root.glob('*-clock.json')))
    entries.extend([root / 'maze-live.stderr', root / 'maze-portable.json', root / 'board-portable.json'])
    with output.open('xb') as dest, subprocess.Popen(['zstd', '-q', '-1', '-c'], stdin=subprocess.PIPE, stdout=dest) as proc:
        with tarfile.open(fileobj=proc.stdin, mode='w|', format=tarfile.USTAR_FORMAT) as archive:
            for source in entries:
                entry = tarfile.TarInfo(str(source.relative_to(root)))
                entry.size = source.stat().st_size
                entry.mode = 0o644
                with source.open('rb') as data:
                    archive.addfile(entry, data)
        proc.stdin.close()
        if proc.wait():
            raise RuntimeError('Failed to archive the recorded comparison')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    retain(args.root, args.output)
