"""Read the original organizer pictures and compare two independently played routes."""
import argparse
from hashlib import sha256
import json
from pathlib import Path


def read_json(path):
    return json.loads(path.read_text())


def outcome(root):
    game = read_json(root / 'practice.json')
    native, = read_json(root / 'gga_run_details.json')['per_game_results']
    assert native['status'] == 'ok' and native['steps'] == game['steps']
    return dict(notebook=game['notebook_sha256'], agent=game['source_sha256'], date=game.get('practice_date'),
                game_seconds=game['game_s'], turns=game['steps'], missing=game['decision_grid']['unobserved_points'],
                refused=game['refused'], dropped=game['dropped'], errors=game['agent_errors'],
                score=game['practice_score']['value'], peak=game['displayed_peak'],
                first_new_floor=next((x['first_new_frame'] / 20 for x in game['floor_transitions']), None),
                floors=[dict(floor=x['new_floor'], seconds=x['first_new_frame']/20) for x in game['floor_transitions']],
                source=game['request_recording']['archive_sha256'])


def replies(root):
    return [json.loads(line) for line in (root / 'turns.jsonl').read_text().splitlines()]


def compare(parent, trial):
    a, b = replies(parent), replies(trial)
    by_frame = {row['frame']: row for row in b}
    shared = [(row, by_frame[row['frame']]) for row in a if row['frame'] in by_frame]
    def command(row):
        return row['tool'], row['params']
    split = next((i for i, (x, y) in enumerate(shared) if command(x) != command(y)), len(shared))
    prefix = shared[:split + 1]
    first = None
    if split < len(shared):
        x, y = shared[split]
        first = dict(frame=x['frame'], seconds=x['seconds'], release=command(x), trial=command(y),
                     jpeg_sha256=[x['image_sha256'], y['image_sha256']])
    return dict(release=outcome(parent), trial=outcome(trial), shared_turns=len(shared),
                matched_action_prefix=split, first_difference=first,
                pictures_through_split=len(prefix),
                identical_pictures_through_split=sum(x['image_sha256'] == y['image_sha256'] for x, y in prefix))


def july_pictures(root, output):
    from agent import dungeon_scene
    from practice_replay import episodes, turns

    _, ((run, source),) = episodes(root)
    previous = {}
    pictures = {}
    inputs = []
    for request, row, jpeg in turns(run, source):
        if row['frame'] < 72:
            continue
        if row['frame'] > 112:
            break
        fields = request.args[0].dict_value.payload_map['observation'].dict_value.payload_map
        strip = fields['frames'].list_value.payloads
        assert strip[-1].tuple_value.payloads[1].bytes_value == jpeg
        for item in strip:
            stamp, image = item.tuple_value.payloads
            frame = round(20 * stamp.float_value)
            assert abs(frame / 20 - stamp.float_value) < .001 and frame not in pictures
            camera = image.bytes_value
            cells, hud = dungeon_scene(camera)
            at = cells.index('@') if cells.count('@') == 1 else None
            digest = sha256(camera).hexdigest()
            if frame >= 72:
                pictures[frame] = dict(frame=frame, sha256=digest, player=at, battery_tile=cells[339], hud=hud)
                if output:
                    output.mkdir(exist_ok=True, parents=True)
                    (output / f'{frame}.jpg').write_bytes(camera)
        if previous:
            receipt = row['previous']
            assert receipt['tool'] == previous['tool'] and receipt['frame'] == row['frame'] and receipt['ok']
            assert not any(receipt.get(k) for k in ('error','dropped','notice','replaced'))
            inputs.append(dict(issued=previous['frame'], command=previous['params'].get('key', previous['tool']),
                               run_frame=receipt['run_frame'], received_frame=receipt['received_frame'],
                               receipt_frame=row['frame']))
        previous = row
    arrivals = {}
    for cell in (339,340,341,342,343,344):
        frame = next((f for f, p in pictures.items() if p['player'] == cell and p['hud'].get('floor') == 1), None)
        arrivals[cell] = frame / 20 if frame is not None else None
    return dict(first_seen_seconds=arrivals, pictures=list(pictures.values()), accepted_inputs=inputs)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('runs', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--pictures', type=Path)
    args = parser.parse_args()
    root = args.runs
    dates = dict(july23='july23', april='april', september='september')
    pairs = {key:compare(root / (name+'-parent'), root / (name+'-trial')) for key, name in dates.items()}
    pairs['july23_handoff'] = compare(root / 'july23-parent', root / 'july23-handoff')
    optical = {name:july_pictures(root / ('july23-'+name), args.pictures / name if args.pictures else None)
               for name in ('parent','trial','handoff')}
    control = read_json(root / 'stock-check/comparison.json')
    result = dict(pairs=pairs, july_camera=optical, default_control=dict(release=outcome(root/'stock-opening'),
                  trial_status=control['status'], trial=control['comparison_notebook'], matched=control['matched_prefix']))
    args.output.write_text(json.dumps(result, indent=2, allow_nan=False) + '\n')


if __name__ == '__main__':
    main()
