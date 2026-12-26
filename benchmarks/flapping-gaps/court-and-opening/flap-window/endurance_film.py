"""Encode every original JPEG of the 90-second game at its recorded camera rate."""
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys


def film(folder, output):
    packets = json.loads((folder / "pictures.json").read_bytes())
    fps = packets[0]["info"]["fps"]
    frames = {round(t * fps): key for p in packets for t, key in p["recent"]}
    if fps != 20 or sorted(frames) != list(range(1, 1797)):
        raise ValueError("Expected the complete original endurance recording")
    command = ["ffmpeg", "-nostdin", "-loglevel", "error", "-n", "-f", "image2pipe",
               "-framerate", str(fps), "-c:v", "mjpeg", "-i", "pipe:0", "-an", "-c:v", "libx264",
               "-preset", "fast", "-crf", "19", "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(output)]
    with subprocess.Popen(command, stdin=subprocess.PIPE) as encoder:
        with encoder.stdin as stream:
            for tick in sorted(frames):
                key = frames[tick]
                raw = (folder / "pictures" / (key + ".jpg")).read_bytes()
                if sha256(raw).hexdigest() != key:
                    raise ValueError(f"Changed picture at frame {tick}")
                stream.write(raw)
        if encoder.wait():
            raise RuntimeError("Could not encode the game")
    probe = subprocess.check_output(["ffprobe", "-v", "error", "-select_streams", "v:0",
                                    "-show_entries", "stream=nb_frames,avg_frame_rate,width,height,duration",
                                    "-of", "json", str(output)])
    track, = json.loads(probe)["streams"]
    assert int(track["nb_frames"]) == len(frames) and track["avg_frame_rate"] == "20/1"
    return {**track, "sha256": sha256(output.read_bytes()).hexdigest(), "bytes": output.stat().st_size}


if __name__ == "__main__":
    print(json.dumps(film(*map(Path, sys.argv[1:])), indent=2))
