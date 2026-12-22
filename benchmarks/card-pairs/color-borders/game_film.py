"""Save the fresh shuffle at the original speed, through the last delivered picture."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import tarfile


def frame_clock(packets, *, allow_gaps=False):
    clock = {}
    for packet in packets:
        for time, key in packet["recent"]:
            tick = round(time * 20)
            if abs(tick - time * 20) > 1e-5 or clock.setdefault(tick, key) != key:
                raise ValueError("The organizer clock or delivered picture differs")
    if not clock or min(clock) < 1:
        raise ValueError("Expected positive organizer camera ticks")
    if not allow_gaps and len(clock) != max(clock):
        raise ValueError("The game film has gaps in its original pictured frames")
    return clock


def render(archive, output):
    with tarfile.open(archive) as bundle:
        packets = json.load(bundle.extractfile("pictures.json"))
        clock = frame_clock(packets)
        data = {}
        for member in bundle:
            if member.isfile() and member.name.startswith("pictures/"):
                key = Path(member.name).stem
                jpeg = bundle.extractfile(member).read()
                if sha256(jpeg).hexdigest() != key:
                    raise ValueError("Archived JPEG differs")
                data[key] = jpeg
    with subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "image2pipe", "-framerate", "20",
                           "-vcodec", "mjpeg", "-i", "-", "-an", "-c:v", "libx264", "-preset", "fast",
                           "-crf", "18", "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(output)],
                          stdin=subprocess.PIPE) as enc:
        for frame in sorted(clock):
            enc.stdin.write(data[clock[frame]])
        enc.stdin.close()
        if enc.wait():
            raise RuntimeError("Could not encode the original game footage")
    return dict(frames=len(clock), first_game_seconds=min(clock)/20, last_game_seconds=max(clock)/20,
                duration_s=len(clock)/20)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive", type=Path)
    cli.add_argument("output", type=Path)
    args = cli.parse_args()
    print(json.dumps(render(args.archive, args.output), indent=2))
