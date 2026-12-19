"""Run four ordinary July games and time the gateway and notebook threads."""
from datetime import date
from hashlib import sha256
import json
import os
from pathlib import Path
import sys
from types import SimpleNamespace
from uuid import uuid4

from sched_probe import install
import rpc_probe

project, official, book, output = [Path(arg).resolve() for arg in sys.argv[1:]]
ids = json.loads(Path(__file__).with_name("identity.json").read_bytes())
assert sha256(book.read_bytes()).hexdigest() == ids["candidate"]
sys.path[:0] = [str(project), str(official)]
import practice_notebook as practice

trace = output.with_name(output.name + "-trace")
trace.mkdir()
os.environ.update(SDCP_PRACTICE_RPC_PROJECT=str(project), SDCP_PRACTICE_RPC_OFFICIAL=str(official),
                  SDCP_PRACTICE_RPC_SESSION=uuid4().hex, SDCP_PRACTICE_RPC_TRACE=str(trace))
practice.__file__ = str(Path(__file__).with_name("serve_hook.py"))
normal = practice.run_games

def timed(*args, **kwargs):
    install()
    rpc_probe.gateway()
    return normal(*args, **kwargs)

practice.run_games = timed
practice.practice(SimpleNamespace(notebook=book, output=output, games="all", minutes=.5,
                                  practice_date=date(2026, 7, 23), hash_frames=True,
                                  profile_decisions=True, reuse_tool_catalog=True), official)
