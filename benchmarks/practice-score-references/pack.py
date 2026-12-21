"""Pack the original gateway and scoreboard evidence, plus the frames used in the film."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import tarfile


def pack(root, destination, opening_film, maze_film):
    files = {Path(name) for name in ('practice.json', 'submission.parquet', 'gga_run_details.json')}
    saved = json.loads((root/'practice.json').read_bytes())
    for episode in saved.get('episodes', [saved]):
        folder = Path(episode['evidence_directory'])
        base = root/folder
        turns = list(map(json.loads, (base/'turns.jsonl').read_text().splitlines()))
        digest_by_frame = {r['frame']: r['image_sha256'] for r in turns}
        for name in ('turns.jsonl', 'practice.json', 'last-hud.json', 'last-hud.jpg',
                     'last-result.json', 'last-result.jpg', 'race-peak.jpg'):
            if (base/name).exists():
                files.add(folder/name)
        for attempt in episode.get('maze_attempts', []):
            for field in ('peak', 'opening', 'depletion'):
                if attempt[field]:
                    files.add(folder/attempt[field]['image'])
        for pic in (episode.get('cave_survival', {}).get('best_battle_hud_interval') or {}).get('images', {}).values():
            files.add(folder/pic['image'])
        frames = set((episode.get('opening_layout') or {}).get('frames', []))
        if opening_film:
            frames.update(t['frame'] for t in turns if t['seconds'] <= 8.2)
        for frame in frames:
            jpeg = folder/'opening'/f'{frame:05d}.jpg'
            assert sha256((root/jpeg).read_bytes()).hexdigest() == digest_by_frame[frame]
            files.add(jpeg)
        if maze_film:
            pictures = {p.stem: p for p in (base/'terrain-pictures').glob('*.jpg')}
            candidates = [t for t in turns if t['image_sha256'] in pictures and t.get('hud')]
            # Two early pictures show how the first attempt got to the recurring floor.
            for second in (20, 40):
                turn = min(candidates, key=lambda r: abs(r['seconds']-second))
                pic = pictures[turn['image_sha256']]
                assert sha256(pic.read_bytes()).hexdigest() == turn['image_sha256']
                files.add(pic.relative_to(root))
    with tarfile.open(destination, 'w:xz', preset=1) as bundle:
        for path in sorted(files):
            bundle.add(root/path, arcname=str(path), recursive=False)
    print(f'{len(files)} files in {destination.name} ({destination.stat().st_size:,} bytes)')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('run', type=Path)
    parser.add_argument('tar_xz', type=Path)
    parser.add_argument('--opening-film', action='store_true')
    parser.add_argument('--maze-film', action='store_true')
    args = parser.parse_args()
    pack(args.run, args.tar_xz, args.opening_film, args.maze_film)
