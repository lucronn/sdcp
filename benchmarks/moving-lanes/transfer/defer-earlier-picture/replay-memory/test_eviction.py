"""Exercise a late repeat of a JPEG after eight other pictures have displaced it."""
from argparse import ArgumentParser
import json
from pathlib import Path
import runpy
import shutil
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

from check import REPLAY


def verify(source, kit, camera):
    packets = json.loads((camera/"pictures.json").read_bytes())[:4]
    turns = [json.loads(s) for s in (camera/"turns.jsonl").read_bytes().splitlines()[:4]]
    key = packets[0]["image"]
    between = {digest for packet in packets[1:3] for _,digest in packet["recent"]}
    assert len(between) == 8 and key not in between
    packets[3]["image"] = turns[3]["image_sha256"] = key
    packets[3]["recent"][-1][1] = key
    with TemporaryDirectory() as scratch:
        root = Path(scratch)
        (root/"pictures").mkdir()
        (root/"pictures.json").write_text(json.dumps(packets))
        (root/"turns.jsonl").write_text("".join(json.dumps(row)+"\n" for row in turns))
        shutil.copyfile(camera/"practice.json",root/"practice.json")
        for digest in {value for packet in packets for _,value in packet["recent"]}:
            name = digest+".jpg"
            shutil.copyfile(camera/"pictures"/name,root/"pictures"/name)
        target = root/"pictures"/(key+".jpg")
        reads = 0
        def read_original(path):
            nonlocal reads
            data = original_read(path)
            if path == target:
                reads += 1
                if reads == 2:
                    return data[:-1]
            return data
        original_read = Path.read_bytes
        replay = runpy.run_path(str(REPLAY))["replay"]
        with patch.object(Path,"read_bytes",read_original):
            try:
                replay(source,kit,root)
            except ValueError as error:
                if str(error) != f"Original JPEG differs from its recorded hash: {key}":
                    raise
            else:
                raise AssertionError("An evicted JPEG was served without rechecking the original")
        assert reads == 2
    print("A second physical read rejected the changed JPEG after eight intervening pictures.")


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("source","kit","camera"):
        cli.add_argument(name,type=lambda v:Path(v).resolve())
    args = cli.parse_args()
    verify(args.source,args.kit,args.camera)
