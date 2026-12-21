"""Draw the two car-filter rectangles on original replay pictures at their 5 Hz cadence."""
import argparse
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from PIL import Image, ImageDraw, ImageFont
from racing_trial import HERE, digest, load, packet_loader, unpack

PANEL = 384
Y = 121
X = (32, 452)
N = 60
BG = '#141b22'
WHITE = '#f0f3f5'
MUTED = '#b2c0c8'
BLUE = '#66b7ff'
MINT = '#72e6ba'


def render(source, fonts, out):
    sys.path.insert(0, str(source.resolve()))
    import agent

    assert digest(Path(agent.__file__)) == load(HERE/'frozen.json')['agent']
    timing = load(HERE/'linux-first.json')
    trace = timing['traces']['linux-installed']
    assert trace['parent'] == trace['candidate']
    rows = trace['parent']
    with TemporaryDirectory() as tmp:
        work = Path(tmp)
        unpack(work)
        packets = packet_loader()(work/'linux-installed')
        def moving(start):
            reads = [r[2] for r in rows[start:start+N]]
            if len(reads) != N or any(len(r) != 1 or r[0] is None for r in reads):
                return -1
            return sum(abs(a[0][0]-b[0][0]) for a,b in zip(reads, reads[1:]))
        start = max(range(len(rows)-N+1), key=moving)
        assert moving(start) > 0
        typography = [ImageFont.truetype(str(fonts/f), s) for f,s in
                      [('dm-sans-bold.ttf',32), ('dm-sans-bold.ttf',22), ('dm-sans.ttf',19)]]
        manifest = []
        movie = work/'search.mp4'
        with subprocess.Popen(['ffmpeg','-hide_banner','-loglevel','error','-y',
                '-f','rawvideo','-pixel_format','rgb24','-video_size','868x594','-framerate','5',
                '-i','-','-an','-c:v','libx264','-preset','fast','-crf','16','-pix_fmt','yuv420p',
                '-movflags','+faststart',str(movie)], stdin=subprocess.PIPE) as enc:
            for idx in range(start,start+N):
                obs,tool,params = packets[idx]
                number, jpeg, readings, got_tool, got_params = rows[idx]
                assert sha256(obs.image).hexdigest() == jpeg
                assert (number,tool,params) == (obs.frame,got_tool,got_params)
                if idx > start:
                    assert rows[idx-1][0]+4 == number
                board = agent.track_image(obs.image)
                assert board.size == (256,256)
                ink = agent.race_colors(board).car.crop((0,128,256,256)).getbbox()
                left,top,right,bottom = ink
                region = (max(0,left-6), max(128,128+top-6), min(256,right+6), min(256,128+bottom+6))
                pixels = (region[2]-region[0])*(region[3]-region[1])
                cx,cy,health = readings[0]
                assert region[0] <= cx < region[2] and region[1] <= cy < region[3]
                page = Image.new('RGB',(868,594),BG)
                draw = ImageDraw.Draw(page)
                draw.text((32,17),'Finding the car in Off Line',font=typography[0],fill=WHITE)
                draw.text((32,64),'Released player',font=typography[1],fill=BLUE)
                draw.text((452,64),'Trial player',font=typography[1],fill=MINT)
                draw.text((32,92),'Filter the bottom half',font=typography[2],fill=MUTED)
                draw.text((452,92),'Filter around the visible ink',font=typography[2],fill=MUTED)
                base = board.resize((PANEL,PANEL),Image.Resampling.NEAREST)
                for x,rect,accent in zip(X,[(0,128,256,256), region],[BLUE,MINT]):
                    page.paste(base,(x,Y))
                    rect = (x+int(rect[0]*1.5), Y+int(rect[1]*1.5),
                            x+int(rect[2]*1.5)-1, Y+int(rect[3]*1.5)-1)
                    draw.rectangle(rect,outline=accent,width=3)
                    px,py = x+round(cx*1.5),Y+round(cy*1.5)
                    draw.ellipse((px-15,py-15,px+15,py+15),outline='#182c3f',width=3)
                    draw.ellipse((px-15,py-15,px+15,py+15),outline='white',width=1)
                draw.text((32,516),'32,768 pixels',font=typography[1],fill=BLUE)
                draw.text((452,516),f'{pixels:,} pixels',font=typography[1],fill=MINT)
                draw.text((32,556),f'Game time {number/20:.1f}s    •    Both readers found the car at ({cx}, {cy}).',
                          font=typography[2],fill=WHITE)
                enc.stdin.write(page.tobytes())
                manifest.append(dict(frame=number,jpeg=jpeg,region=region,center=[cx,cy],pixels=pixels))
            enc.stdin.close()
            if enc.wait():
                raise RuntimeError('FFmpeg failed to write the comparison')
        probe = subprocess.check_output(['ffprobe','-v','error','-select_streams','v',
            '-show_entries','stream=nb_frames,avg_frame_rate,width,height','-of','json',str(movie)])
        video, = json.loads(probe)['streams']
        assert (video['nb_frames'],video['avg_frame_rate'],video['width'],video['height']) == (str(N),'5/1',868,594)
        out.mkdir(exist_ok=True)
        (out/'car-search.mp4').write_bytes(movie.read_bytes())
        report = dict(source='linux-installed',first_timing=digest(HERE/'linux-first.json'),
                      movie=digest(movie),cadence=5,frames=manifest)
        (out/'film-frames.json').write_text(json.dumps(report,indent=2)+'\n')


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ('source','fonts','out'):
        cli.add_argument(name,type=Path)
    render(**vars(cli.parse_args()))
