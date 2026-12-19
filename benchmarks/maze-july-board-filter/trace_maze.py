"""Repeat the July maze with the existing local practice RPC clocks."""
from datetime import date
from hashlib import sha256
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "decision-timing/rpc-boundaries"))
from join_trace import main as pack_trace
from trace_race import main as play


if __name__ == "__main__":
    project, kit, notebook, run, output = (Path(s).resolve() for s in sys.argv[1:])
    identity = json.loads((HERE / "identity.json").read_bytes())
    assert sha256(notebook.read_bytes()).hexdigest() == identity["candidate"]
    play(project, kit, notebook, run, game="blarglike", practice_date=date(2026, 7, 23), reuse_tool_catalog=True)
    pack_trace(run, output, game="blarglike")
