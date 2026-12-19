"""Timing-only wrappers for the two original sides of a same-host practice exchange."""
from functools import wraps
import json
import os
from pathlib import Path
from threading import local
import time

def clock_header(role):
    folder=Path(os.environ['SDCP_PRACTICE_RPC_TRACE'])
    clock=time.get_clock_info('perf_counter')
    domain=dict(session=os.environ['SDCP_PRACTICE_RPC_SESSION'],host=os.uname().nodename,
                implementation=clock.implementation,monotonic=clock.monotonic,role=role,pid=os.getpid())
    (folder/(role+'-clock.json')).write_text(json.dumps(domain))
    return folder

def journal(role):
    folder=clock_header(role)
    return (folder/(role+'.jsonl')).open('x',buffering=1)

def stamp(row,key):
    row[key]=[time.perf_counter_ns(),time.thread_time_ns()]

def bracket(obj,name,state,first,last):
    original=getattr(obj,name)
    @wraps(original)
    def measure(*args,**kwargs):
        row=getattr(state,'row',None)
        if row is None:
            return original(*args,**kwargs)
        if first in row:
            row['duplicate']=first
        stamp(row,first)
        try:
            return original(*args,**kwargs)
        finally:
            stamp(row,last)
    setattr(obj,name,measure)

def gateway():
    from kaggle_evaluation.gga_gateway import GGAGateway
    from kaggle_evaluation.core.relay import Client
    state=local();log=journal('gateway')
    request=GGAGateway._observation_request
    predict=GGAGateway.predict
    @wraps(request)
    def measured_request(self,obs,tools):
        row=dict(frame=obs['frame'],seconds=obs['elapsed_s'])
        if getattr(state,'row',None) is not None:row['duplicate']='request'
        state.row=row;stamp(row,'request_start')
        try:
            return request(self,obs,tools)
        finally:
            stamp(row,'request_done')
    @wraps(predict)
    def measured_predict(self,*args,**kwargs):
        row=getattr(state,'row',None)
        if row is None:return predict(self,*args,**kwargs)
        stamp(row,'predict_start')
        try:
            return predict(self,*args,**kwargs)
        finally:
            stamp(row,'predict_done')
            log.write(json.dumps(row,separators=(',',':'))+'\n')
            state.row=None
    GGAGateway._observation_request=measured_request
    GGAGateway.predict=measured_predict
    bracket(Client,'_send_with_deadline',state,'client_send','client_return')

def notebook(record=None):
    from kaggle_evaluation.core.relay import KaggleEvaluationServiceServicer
    from kaggle_evaluation.gga import gga_inference_server as server
    state=local()
    if record is None:
        log=journal('notebook')
        def record(row):
            log.write(json.dumps(row,separators=(',',':'))+'\n')
    else:
        clock_header('notebook')
    receive=KaggleEvaluationServiceServicer.Send
    observation=server._reconstruct_observation
    loader=server._load_agent
    @wraps(receive)
    def receive_call(self,request,context):
        if request.name!='predict':return receive(self,request,context)
        row={};state.row=row;stamp(row,'server_enter')
        try:
            return receive(self,request,context)
        finally:
            stamp(row,'server_return')
            if 'frame' in row:record(row)
            state.row=None
    @wraps(observation)
    def rebuild(obs):
        row=getattr(state,'row',None)
        if row is None:return observation(obs)
        row.update(frame=obs['frame'],seconds=obs['elapsed_s'])
        stamp(row,'observation_start')
        try:return observation(obs)
        finally:stamp(row,'observation_done')
    @wraps(loader)
    def load_agent(*args,**kwargs):
        agent=loader(*args,**kwargs)
        bracket(agent,'step',state,'agent_start','agent_done')
        return agent
    KaggleEvaluationServiceServicer.Send=receive_call
    server._reconstruct_observation=rebuild
    server._load_agent=load_agent
