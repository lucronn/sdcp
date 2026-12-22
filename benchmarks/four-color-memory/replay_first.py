"""Rebuild the tested first-answer notebook and replay every original camera turn."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from types import SimpleNamespace

from control import build


def replay(records, kit, release):
    sys.path.insert(0, str(kit))
    from first_answer import Agent
    with TemporaryDirectory() as tmp:
        rebuilt = Path(tmp) / "first.ipynb"
        build(release, rebuilt, first_answer=True)
        digest = sha256(rebuilt.read_bytes()).hexdigest()
    for seed in ("a", "b"):
        run = records / ("first-" + seed)
        assert json.loads((run / "practice.json").read_bytes())["notebook_sha256"] == digest
        packets = json.loads((run / "pictures.json").read_bytes())
        info = packets[0]["info"]
        player = Agent()
        total = 0
        lines = (run / "turns.jsonl").read_text().splitlines()
        for packet, line in zip(packets, lines, strict=True):
            recent = [(t, (run / "pictures" / (key + ".jpg")).read_bytes()) for t, key in packet["recent"]]
            obs = SimpleNamespace(info=info, elapsed_s=packet["seconds"], frames=recent)
            reply = player.step(obs, None)
            turn = json.loads(line)
            if (reply.tool, reply.params) != (turn["tool"], turn["params"]):
                raise ValueError(f"Different reply on game {seed}, frame {packet['frame']}")
            total += 1
        print(f"Game {seed}: reproduced {total} replies")


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    for name in ("records", "kit", "release"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    replay(args.records, args.kit, args.release)
