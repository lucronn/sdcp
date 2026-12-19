"""Archive one completed maze, checking its actual response bytes with the organizer codec."""

import gzip
import json
import os
import shutil
import sys
from pathlib import Path
from typing import Any

from wire import FRAMES, HEADER, STRIDE

HERE = Path(__file__).resolve().parent
sys.path.insert(
    0, os.environ.get("SDCP_ORIGINAL_RPC_PROBE", str(HERE.parent / "decision-timing/rpc-boundaries"))
)
from join_trace import main as pack_clocks


def pack(run, official, output):
    sys.path.insert(0, str(official))
    from kaggle_evaluation.core import relay

    trace = run.parent / (run.name + "-trace")
    output.mkdir()
    pack_clocks(run, output / "rpc.json.gz", game="blarglike")
    for name in ("practice.json", "gga_run_details.json", "submission.parquet"):
        shutil.copyfile(run / name, output / name)
    for role in ("encoder", "decoder"):
        raw = (trace / (role + ".bin")).read_bytes()
        assert len(raw) == STRIDE * len(FRAMES)
        (output / (role + ".bin.gz")).write_bytes(gzip.compress(raw, mtime=0))
    turns = [json.loads(line) for line in (run / "turns.jsonl").read_bytes().splitlines()]
    for turn in turns:
        offset = FRAMES.index(turn["frame"]) * STRIDE
        calls, frame, _, _, _, size = HEADER.unpack_from(raw, offset)
        assert calls == 1 and frame == turn["frame"]
        encoded = raw[offset + HEADER.size : offset + HEADER.size + size]
        response = relay.kaggle_evaluation_proto.KaggleEvaluationResponse.FromString(encoded)
        action = relay.deserialize(response.payload, Any)
        assert (action["tool"], action["params"]) == (turn["tool"], turn["params"])
    print(f"Organizer codec matched all {len(turns)} replies with their original controls.")


if __name__ == "__main__":
    pack(*(Path(a).resolve() for a in sys.argv[1:]))
