"""Measure the extra bytes needed for replay beside an already retained camera."""

from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "unfamiliar-paddle"))
from camera_replay import camera_turns, episodes


def measure(root):
    from kaggle_evaluation.core.relay import Client

    def serialize(*args):
        return Client.serialize_request(None, *args)

    metrics = {}
    with TemporaryDirectory() as tmp:
        for game, folder, steps in episodes(root):
            packed = Path(tmp) / (game + ".zst")
            original = sha256()
            total = 0
            # This is the ordinary practice recorder's Zstd command, one independent stream per game.
            with (
                packed.open("xb") as output,
                subprocess.Popen(
                    ["zstd", "-q", "-1", "-T1", "--long=26", "-c"],
                    stdin=subprocess.PIPE,
                    stdout=output,
                ) as compressor,
            ):
                for _, _, _, _, request in camera_turns(folder, steps, serialize):
                    data = request.SerializeToString(deterministic=True)
                    original.update(data)
                    total += len(data)
                    compressor.stdin.write(data)
                compressor.stdin.close()
                if compressor.wait():
                    raise RuntimeError("Could not compress the complete requests")
            restored = sha256()
            length = 0
            with subprocess.Popen(
                ["zstd", "-qdc", str(packed)], stdout=subprocess.PIPE
            ) as decoder:
                for data in iter(lambda: decoder.stdout.read(1024 * 1024), b""):
                    restored.update(data)
                    length += len(data)
                if (
                    decoder.wait()
                    or length != total
                    or original.digest() != restored.digest()
                ):
                    raise ValueError(
                        "Independent full request stream did not restore byte for byte"
                    )
            metrics[game] = dict(
                turns=steps,
                wire_bytes=total,
                wire_stream_sha256=original.hexdigest(),
                zstd_request_bytes=packed.stat().st_size,
                context_bytes=(folder / "camera-requests.jsonl").stat().st_size,
                jpeg_bytes=sum(
                    p.stat().st_size for p in (folder / "pictures").glob("*.jpg")
                ),
                camera_index_bytes=(folder / "pictures.json").stat().st_size,
            )
            packed.unlink()
    return metrics


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("camera", type=Path)
    parser.add_argument("official", type=Path)
    parser.add_argument("output", type=Path)
    a = parser.parse_args()
    sys.path.insert(0, str(a.official.resolve()))
    result = measure(a.camera)
    a.output.write_text(json.dumps(result, indent=2) + "\n")
    print(
        sum(x["zstd_request_bytes"] for x in result.values()),
        "→",
        sum(x["context_bytes"] for x in result.values()),
    )
