"""Make portable copies of recorded requests and verify every original byte."""
import argparse
from hashlib import file_digest, sha256
import json
from pathlib import Path
import shutil
import subprocess

import pyarrow as pa


def stream_hash(path):
    total = 0
    digest = sha256()
    with pa.input_stream(str(path), compression='zstd') as source:
        while chunk := source.read(1 << 20):
            total += len(chunk)
            digest.update(chunk)
    return total, digest.hexdigest()


def pack(source, destination):
    original = json.loads((source / 'practice.json').read_bytes())
    stamp = original['request_recording']
    archive = source / 'requests.zst'
    with archive.open('rb') as raw, (source / 'turns.jsonl').open('rb') as ledger:
        if file_digest(raw, 'sha256').hexdigest() != stamp['archive_sha256'] or file_digest(ledger, 'sha256').hexdigest() != stamp['ledger_sha256']:
            raise ValueError('Original files differ from the practice receipt')
    destination.mkdir(parents=True, exist_ok=False)
    out = destination / archive.name
    try:
        with out.open('xb') as compact, pa.input_stream(str(archive), compression='zstd') as data:
            with subprocess.Popen(['zstd', '-q', '-1', '-T1', '--long=26', '-c'], stdin=subprocess.PIPE, stdout=compact) as proc:
                shutil.copyfileobj(data, proc.stdin, 1 << 20)
                proc.stdin.close()
                if proc.wait():
                    raise RuntimeError('Zstandard encoding failed')
        old_id = stream_hash(archive)
        if old_id != stream_hash(out):
            raise ValueError('A decompressed request byte differs')
        with out.open('rb') as compact:
            compact_digest = file_digest(compact, 'sha256').hexdigest()
        updated = dict(stamp, archive_sha256=compact_digest, compressed_bytes=out.stat().st_size)
        for name in ('gga_run_details.json', 'turns.jsonl'):
            shutil.copyfile(source / name, destination / name)
        shutil.copyfile(source / 'practice.json', destination / 'original-practice.json')
        receipt = dict(original, request_recording=updated)
        (destination / 'practice.json').write_text(json.dumps(receipt, indent=2) + '\n')
        return dict(game=original['game'], turns=original['steps'], original_bytes=archive.stat().st_size,
                    compact_bytes=out.stat().st_size, original_sha256=stamp['archive_sha256'],
                    compact_sha256=compact_digest, restored_bytes=old_id[0], restored_sha256=old_id[1])
    except BaseException:
        # Only remove the fresh copy this call owns.
        shutil.rmtree(destination)
        raise


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    print(json.dumps(pack(args.source, args.output), indent=2))
