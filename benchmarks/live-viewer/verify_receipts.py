"""Reconcile the organizer's callback times and the two independent VM measurements."""
import json
from pathlib import Path
from zlib import crc32
from PIL import Image

ROOT = Path(__file__).resolve().parent
def read(name):
    return json.loads((ROOT / name).read_text())

def main():
    run = read('organizer-run.json')
    observations = run['observations']
    assert len(observations) >= 2 and len({o['session'] for o in observations}) == 1
    for prev, cur in zip(observations, observations[1:]):
        assert all(cur[k] > prev[k] for k in ('turn','frame','seconds'))
    for row in observations:
        original = ROOT / row['file']
        assert crc32(original.read_bytes()) == row['image_crc32']
        with Image.open(original) as im:
            assert im.format == 'JPEG' and im.size == (1600,1000)
            im.verify()
    assert run['status'] == 'ok' and run['turns'] >= observations[-1]['turn'] and run['replay_seconds'] > 0
    modes = [m['mode'] for m in run['modes']]
    live = next(i for i,m in enumerate(modes) if 'Live agent' in m)
    assert any('replay' in m.lower() for m in modes[live + 1:])
    nav = read('vm-input.json')
    assert nav['movement_inputs'] >= nav['changed_scene_over_four_percent'] >= 2
    assert {r['key'] for r in nav['examples']} == {'ArrowUp','ArrowRight'}
    for r in nav['examples']:
        assert r['to_frame'] > r['from_frame'] and r['up_seq'] > r['down_seq']
        assert r['before'] != r['after'] and .04 <= r['changed_fraction'] <= 1
    picture = read('live-vm.json')['samples']
    assert len({r['scene_sha256'] for r in picture}) >= 3
    assert picture[-1]['video_frames_received'] > picture[0]['video_frames_received']
    print(f"Verified {len(observations)} organizer JPEGs, {run['turns']} decisions, forward and turn receipts, and {len(picture)} spectator samples.")

if __name__ == '__main__':
    main()
