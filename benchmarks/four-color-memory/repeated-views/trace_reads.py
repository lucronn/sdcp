"""Trace each real JPEG decoder call while replaying a recorded board."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import sys

from replay_cpu import replay


def trace_reads(source, kit, episode):
    sys.path[:0] = [str(source), str(kit)]
    import flash_sequence
    raw_thumbnail = flash_sequence.thumbnail
    raw_read = flash_sequence.FlashSequence.read_lights
    decodes = 0
    readings = []

    def thumbnail(jpeg):
        nonlocal decodes
        decodes += 1
        return raw_thumbnail(jpeg)

    def read(player, jpeg):
        before = decodes
        immediate = jpeg == player.last_jpeg
        lights = raw_read(player, jpeg)
        how = "decoded" if decodes != before else ("same" if immediate else "earlier")
        readings.append([sha256(jpeg).hexdigest(), how, decodes, list(lights)])
        return lights

    flash_sequence.thumbnail = thumbnail
    flash_sequence.FlashSequence.read_lights = read
    try:
        replay(source, kit, episode)
    finally:
        flash_sequence.thumbnail = raw_thumbnail
        flash_sequence.FlashSequence.read_lights = raw_read
    camera = [(t,key) for p in json.loads((episode/"pictures.json").read_bytes()) for t,key in p["recent"]]
    assert [k for _,k in camera] == [row[0] for row in readings]
    return [[round(t*20), *row] for (t,_),row in zip(camera, readings, strict=True)]


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("source","kit","episode","output"):
        cli.add_argument(name, type=Path)
    args = cli.parse_args()
    data = trace_reads(args.source.resolve(),args.kit.resolve(),args.episode.resolve())
    args.output.write_text(json.dumps(data,separators=(",",":"))+"\n")
