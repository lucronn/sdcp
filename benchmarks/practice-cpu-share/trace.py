"""Run the frozen July notebook with optional timings at the two reply codecs."""
from datetime import date
from hashlib import sha256
import os
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
timers = os.environ.get("SDCP_ORIGINAL_RPC_PROBE", str(HERE.parent / "decision-timing/rpc-boundaries"))
sys.path.insert(0, timers)
import rpc_probe
import trace_race
import wire

if __name__ == "__main__":
    project, official, notebook, output = (Path(a).resolve() for a in sys.argv[1:])
    assert sha256(notebook.read_bytes()).hexdigest() == "b97c4859c12bda3a5866e28c88f2c07d55bf1e3e12b53c5bdaa8394cdd60f29b"
    os.environ["SDCP_ORIGINAL_RPC_PROBE"] = timers

    def gateway():
        rpc_probe.gateway()
        wire.install_client()

    trace_race.gateway = gateway
    trace_race.__file__ = str(HERE / "trace.py")
    trace_race.main(project, official, notebook, output, game="blarglike",
                    practice_date=date(2026, 7, 23), reuse_tool_catalog=True)
