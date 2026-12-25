"""Restore the original inputs and public model replies for the same-road comparison."""
import argparse
import csv
from hashlib import sha256
import json
from pathlib import Path
import tarfile
from statistics import median

HERE = Path(__file__).resolve().parent
# Digest of (frame, lane, public action) from matched/turns.jsonl in public-races.tar.xz.
REPLIES_SHA256 = '1a3cae9b47bb5312b8c11b0d70e4c39052fb51a3e0b9f650281ea901a8f08fcd'


def generate(project, output):
    research = project / 'openspec/changes'
    pictures = research / 'race-the-quickest-available-vision-driver/research/verification.tar.xz'
    experiment = research / 'race-one-model-with-two-observations/research/public-races.tar.xz'
    with (HERE.parent / 'benchmarks/matched-turns.csv').open() as stream:
        rows = {(int(row['frame']), row['lane']): row for row in csv.DictReader(stream)}
    assert len(rows) == 24
    result = []
    images = {}
    with tarfile.open(pictures) as source, tarfile.open(experiment) as trace:
        records = [json.loads(line) for line in trace.extractfile('matched/turns.jsonl')]
        paired = {(record['frame'], record['lane']): record for record in records}
        assert len(records) == len(paired) and set(rows) == set(paired)
        for frame in sorted({key[0] for key in rows}):
            jpeg = source.extractfile(f'source/{frame}.jpg').read()
            picture_digest = sha256(jpeg).hexdigest()
            encoded = json.dumps(paired[(frame, 'measurements')]['reading'], separators=(',', ':'))
            prompt = paired[(frame, 'screenshot')]['prompt']
            assert paired[(frame, 'measurements')]['prompt'] == prompt + '\nObserved pixels: ' + encoded
            turn = dict(frame=frame, photo=f'frames/{frame}.jpg', payload=encoded, sha256=picture_digest)
            for lane, content in [('screenshot', jpeg), ('measurements', encoded.encode())]:
                csv_row, record = rows[(frame, lane)], paired[(frame, lane)]
                assert csv_row['model'] == record['model'] == 'gpt-6.2-sol'
                assert csv_row['photo'] == record['photo'] == picture_digest
                assert csv_row['content_sha256'] == record['content_sha256'] == sha256(content).hexdigest()
                assert float(csv_row['dispatch_ms']) == record['dispatch_ms']
                assert int(csv_row['observation_bytes']) == record['observation_bytes'] == len(content)
                assert int(csv_row['legal']) == 1
                turn[lane] = dict(ms=record['dispatch_ms'], bytes=len(content), action=record['action'])
            result.append(turn)
            images[turn['photo']] = jpeg
    assert len(result) == 12
    assert [sum(r[k]['ms'] <= 1500 for r in result) for k in ('screenshot', 'measurements')] == [2, 9]
    (output / 'frames').mkdir(parents=True, exist_ok=True)
    for name, content in images.items():
        (output / name).write_bytes(content)
    (output / 'turns.json').write_text(json.dumps(result, indent=2) + '\n')


def held_out_turns():
    """Read the nine matched turns directly from the original follow-up study."""
    source = HERE.parent / 'benchmarks/held-out-racing'
    summary = json.loads((source / 'fresh-results.json').read_bytes())
    lanes = ('screenshot', 'measurements')
    turns = []
    photos = {}
    for course in ('a', 'b'):
        directory = source / 'fresh' / course
        game = json.loads((directory / 'decisions.json').read_bytes())
        replies = {(r['frame'], r['lane']): r for r in game['turns']}
        assert len(game['turns']) == len(replies) == 2 * len(game['bank'])
        for entry in game['bank']:
            frame = entry['frame']
            image = (directory / f'{frame}.jpg').read_bytes()
            digest = sha256(image).hexdigest()
            assert digest == entry['sha256'] and digest not in photos
            measured = replies[frame, 'measurements']
            payload = json.dumps(measured['reading'], separators=(',', ':'))
            assert measured['prompt'] == replies[frame, 'screenshot']['prompt'] + '\nObserved pixels: ' + payload
            turn = dict(frame=frame, photo=f'held-out/{digest}.jpg', payload=payload, sha256=digest)
            for lane, content in zip(lanes, (image, payload.encode()), strict=True):
                row = replies[frame, lane]
                assert row['model'] == 'gpt-6.2-sol' and 'format_error' not in row
                assert row['content_sha256'] == sha256(content).hexdigest() and row['photo'] == digest
                assert len(content) == row['observation_bytes']
                ready_ms = (row['ready_ns'] - row['seen_ns']) / 1_000_000
                turn[lane] = dict(ms=ready_ms, bytes=len(content), action=row['action'])
            photos[digest] = image
            turns.append(turn)
    assert len(turns) == summary['unique_pictures'] == 9
    for lane in lanes:
        times = [turn[lane]['ms'] for turn in turns]
        assert sum(ms <= 1500 for ms in times) == summary['lanes'][lane]['within_1500ms']
        assert round(median(times), 3) == summary['lanes'][lane]['median_ms']
    return turns, photos


def publish_held_out(output):
    turns, photos = held_out_turns()
    directory = output / 'held-out'
    directory.mkdir(exist_ok=True)
    for digest, content in photos.items():
        (directory / f'{digest}.jpg').write_bytes(content)
    (directory / 'turns.json').write_text(json.dumps(turns, indent=2) + '\n')


def check_published(output):
    fresh, photos = held_out_turns()
    assert fresh == json.loads((output / 'held-out/turns.json').read_bytes())
    for digest, source in photos.items():
        assert (output / 'held-out' / f'{digest}.jpg').read_bytes() == source
    with (HERE.parent / 'benchmarks/matched-turns.csv').open() as stream:
        original = {(int(row['frame']), row['lane']): row for row in csv.DictReader(stream)}
    turns = json.loads((output / 'turns.json').read_bytes())
    if len(original) != 24 or [turn['frame'] for turn in turns] != sorted({frame for frame, _ in original}):
        raise ValueError('The published comparison lost a paired turn')
    replies = []
    for turn in turns:
        frame = turn['frame']
        photo = f'frames/{frame}.jpg'
        if turn['photo'] != photo:
            raise ValueError(f'Unexpected photo at frame {frame}')
        image = (output / photo).read_bytes()
        for lane, body in [('screenshot', image), ('measurements', turn['payload'].encode())]:
            source = original[(frame, lane)]
            if (sha256(body).hexdigest() != source['content_sha256'] or
                    turn['sha256'] != source['photo'] or len(body) != int(source['observation_bytes']) or
                    turn[lane]['bytes'] != len(body) or turn[lane]['ms'] != float(source['dispatch_ms'])):
                raise ValueError(f'Published input for {lane} differs at frame {frame}')
            replies.append((frame, lane, turn[lane]['action']))
    encoded = json.dumps(sorted(replies), separators=(',', ':'), sort_keys=True).encode()
    if sha256(encoded).hexdigest() != REPLIES_SHA256:
        raise ValueError('Published steering replies differ from the original model calls')


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('project', type=Path)
    cli.add_argument('output', type=Path)
    args = cli.parse_args()
    generate(args.project, args.output)
