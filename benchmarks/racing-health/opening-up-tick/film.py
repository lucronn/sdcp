"""Show the accepted upward tick and all four resulting live races."""
import argparse
import importlib.util
import json
from pathlib import Path
import subprocess
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('race_film', HERE.parent/'last-clear-turn/film.py')
film = importlib.util.module_from_spec(spec)
spec.loader.exec_module(film)


def render(root, output):
    read = lambda name: json.loads((HERE/name).read_bytes())
    results = read('results.json')
    assert results['conclusions']['o']['eligible']
    repeats = read('repeats.json') if (HERE/'repeats.json').exists() else []
    runs = []
    for role, driver in [('release', 'Released driver'), ('trial', 'Wider driver')]:
        for mode in ('control', 'exchange'):
            case = 'o-' + mode
            group = 'repeat' if case in repeats else 'first'
            path = root/group/case/(case+'-'+role)
            result = results['attempts'][group+'/'+case][role]
            up = any('ArrowUp' in keys for keys in result['keys'])
            runs.append((driver, 'Left then up' if up else 'Left only', film.Camera(path), result['race']))
    target = read('choices.json')['o']
    assert all(cam.frames[target['frame']] == target['picture'] for _, _, cam, _ in runs)
    text, fps = film.text, film.FPS
    cmd = ['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '1280x720',
           '-r', str(fps), '-i', '-', '-an', '-c:v', 'libx264', '-crf', '19', '-pix_fmt', 'yuv420p',
           '-movflags', '+faststart', str(output)]
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as encoder:
        for n in range(24*fps):
            canvas = Image.new('RGB', (1280,720), film.PAPER)
            d = ImageDraw.Draw(canvas)
            if n < 6*fps:
                text(d, 48, 34, 'What did 50 milliseconds of up change?', 47, bold=True)
                text(d, 49, 112, 'Road 467903. Both drivers saw this at 5.40 seconds.', 28, film.MUTED)
                canvas.paste(runs[0][2].at(108,395), (55,193))
                text(d, 505, 233, 'Both steered left.', 36, bold=True)
                text(d, 505, 311, 'One also tapped up for a single tick.', 31)
                text(d, 505, 433, 'I gave each driver the other reply', 30)
                text(d, 505, 479, 'and let it drive the rest of the race.', 30)
            elif n < 16*fps:
                tick = 72 + (n-6*fps)//2
                text(d, 45, 34, 'Four starts from the same picture', 47, bold=True)
                text(d, 46, 108, 'Each car runs its own notebook. Only the 5.40-second command was exchanged.', 25, film.MUTED)
                for i, (driver, keys, cam, _) in enumerate(runs):
                    x = 43+304*i
                    text(d, x, 188, driver, 25, bold=True)
                    text(d, x, 232, keys, 24)
                    canvas.paste(cam.at(tick,273), (x,289))
                text(d, 46, 638, f'Race clock   {tick/fps:.2f} s     |     Half speed', 25, film.MUTED)
            else:
                text(d, 48, 33, 'Two minutes later', 48, bold=True)
                for x, label in ((54,'Driver'),(492,'Command at 5.40 s'),(933,'Score'),(1090,'Crashes')):
                    text(d, x, 155, label, 26, film.MUTED, True)
                for i, (driver, keys, _, data) in enumerate(runs):
                    y = 234+78*i
                    for x, value in ((54,driver),(492,keys),(933,str(data['best'])),(1090,str(len(data['crash_frames'])))):
                        text(d,x,y,value,32,bold=True)
                text(d, 54, 623, '599 verified decisions per car. Scores are the best visible life in each race.', 25, film.MUTED)
            encoder.stdin.write(canvas.tobytes())
        encoder.stdin.close()
        if encoder.wait():
            raise RuntimeError('Video encoding failed')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    render(args.root, args.output)
