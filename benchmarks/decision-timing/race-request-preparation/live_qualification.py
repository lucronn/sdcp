"""Exercise the staged practice CLI, then rebuild every sent request from its input."""
from copy import deepcopy
import gzip
from hashlib import sha256
import json
import os
from pathlib import Path
import runpy
import sys
import time


def main(project, official, notebook, output, mode):
    assert mode in ('stock', 'reuse')
    sys.path[:0] = [str(project), str(official)]
    # The gateway reads these once on import. The ordinary CLI sets the
    # same game, duration and mount immediately before importing the gateway.
    os.environ.update(GGA_ROOT=str(official),GGA_GAMES='off_line',GGA_MINUTES='.5')
    from kaggle_evaluation import gga_gateway
    from kaggle_evaluation.core.relay import Client
    original = gga_gateway.GGAGateway._observation_request
    pending = []

    def timed(self, obs, tools):
        enabled = bool(getattr(self.client.serialize_request, 'reuses_tool_catalog', False))
        assert enabled == (mode=='reuse')
        wall = time.perf_counter_ns()
        cpu = time.thread_time_ns()
        message = original(self,obs,tools)
        used = time.thread_time_ns()-cpu
        elapsed = time.perf_counter_ns()-wall
        digest = sha256(message.SerializeToString(deterministic=True)).hexdigest()
        # Immutable JPEG bytes are shared. Lists, mappings and other mutable
        # inputs belong to this independent after-game comparison.
        pending.append((deepcopy(obs),deepcopy(tools),digest,used,elapsed))
        return message

    program = project/'practice_notebook.py'
    sys.argv = [str(program),str(notebook),str(output),'--official',str(official),
                '--game','off_line','--minutes','.5','--hash-frames','--profile-decisions']
    if mode=='reuse':
        sys.argv.append('--reuse-tool-catalog')
    gga_gateway.GGAGateway._observation_request = timed
    try:
        runpy.run_path(str(program),run_name='__main__')
    finally:
        gga_gateway.GGAGateway._observation_request = original
    rows=[]
    turns=[json.loads(l) for l in (output/'turns.jsonl').read_text().splitlines()]
    for (obs,tools,sent,cpu,wall),turn in zip(pending,turns,strict=True):
        stock = Client.serialize_request(None,'predict',{'observation':obs,'tools':tools})
        expected = sha256(stock.SerializeToString(deterministic=True)).hexdigest()
        assert expected==sent
        assert (obs['frame'],obs['elapsed_s'],sha256(obs['image']).hexdigest())==(
            turn['frame'],turn['seconds'],turn['image_sha256'])
        rows.append(dict(frame=obs['frame'],seconds=obs['elapsed_s'],sent=sent,reference=expected,
                         image=turn['image_sha256'],action=[turn['tool'],turn['params']],previous=turn['previous'],
                         cpu_ns=cpu,wall_ns=wall,relay_ms=turn['relay_ms']))
    receipt=json.loads((output/'practice.json').read_text())
    assert bool(receipt.get('practice_request_builder'))==(mode=='reuse')
    if mode=='reuse':assert receipt['practice_request_builder']=='reuse-tool-catalog'
    assert receipt['game_s']==30 and receipt['steps']==len(rows) and rows
    assert not any(receipt[k] for k in ('agent_errors','dropped','refused','wall_capped_s'))
    fields=('game','game_s','seed','steps','notebook_sha256','source_sha256','agent_errors','dropped',
            'refused','wall_capped_s','practice_request_builder','practice_score','racing','gateway_row')
    result=dict(mode=mode,receipt={k:receipt[k] for k in fields if k in receipt},
                cli=sha256(program.read_bytes()).hexdigest(),
                builder=sha256((project/'practice_tool_catalog.py').read_bytes()).hexdigest(),rows=rows)
    dest=output.parent/(output.name+'.json.gz')
    dest.write_bytes(gzip.compress(json.dumps(result,separators=(',',':')).encode(),mtime=0))
    print(mode,len(rows),'wire messages matched original inputs',flush=True)


if __name__=='__main__':
    main(*map(Path,sys.argv[1:5]),sys.argv[5])
