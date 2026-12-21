"""Record only the delivered maze pictures while the unmodified practice gateway plays."""
import argparse
from datetime import date
import json
from pathlib import Path
import subprocess
import sys


def play(args):
    source = args.source.resolve()
    output = args.output.resolve()
    sys.path.insert(0, str(source))
    import practice_notebook as practice

    original = practice.Observations.record
    meta = output.parent/(output.name+'-camera.jsonl')
    movie = output.parent/(output.name+'-camera.mp4')
    camera = ['ffmpeg','-hide_banner','-loglevel','error','-y','-f','mjpeg','-framerate','5',
              '-i','pipe:0','-vf','scale=960:-2','-an','-c:v','libx264','-preset','veryfast',
              '-threads','2','-crf','17','-pix_fmt','yuv420p','-movflags','+faststart',str(movie)]
    with subprocess.Popen(camera, stdin=subprocess.PIPE) as encoder, meta.open('w') as log:
        def capture(witness, ledger, packet, reply, elapsed):
            original(witness, ledger, packet, reply, elapsed)
            jpeg = packet['image']
            encoder.stdin.write(jpeg)
            log.write(json.dumps([packet['frame'],packet['elapsed_s']])+'\n')
            if any(start <= packet['frame'] <= end for start,end in args.ranges):
                folder = output/'camera-pictures'
                folder.mkdir(exist_ok=True)
                (folder/f"{packet['frame']:05d}.jpg").write_bytes(jpeg)
        practice.Observations.record = capture
        try:
            with practice.official_dataset(args.official.resolve()) as kit:
                practice.practice(args, kit)
        finally:
            practice.Observations.record = original
            encoder.stdin.close()
            if encoder.wait():
                raise RuntimeError('The camera failed to encode the received pictures')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source',type=Path)
    parser.add_argument('notebook',type=Path)
    parser.add_argument('output',type=Path)
    parser.add_argument('--official',type=Path,required=True)
    parser.add_argument('--practice-date',type=date.fromisoformat,required=True)
    parser.add_argument('--minutes',type=float,required=True)
    parser.add_argument('--pictures',dest='ranges',action='append',type=int,nargs=2,
                        default=[(828,884)],metavar=('FIRST_FRAME','LAST_FRAME'),
                        help='Also retain a range of original JPEGs. The first-visit range is frames 828–884.')
    parser.set_defaults(games='blarglike',reuse_tool_catalog=True,hash_frames=True,maze_motion=True,link_opening_frames=True)
    play(parser.parse_args())
