"""Exercise the practice adapter against the official serializer and ordinary client shapes."""
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import sys


def exercise(official, sample, module=None):
    sys.path.insert(0,str(official))
    from benchmark import controls, opened, wire
    from builder import stock
    if module is None:
        from builder import attach_catalog
    else:
        import importlib.util
        spec=importlib.util.spec_from_file_location('installed_practice_tool_catalog',module)
        installed=importlib.util.module_from_spec(spec)
        spec.loader.exec_module(installed)
        attach_catalog=installed.attach_catalog
    _,obs,tools=opened(sample)
    assert len(controls(obs,tools))==13
    sentinel=object()
    calls=[]
    class Client:
        def serialize_request(self,name,/,*args,**kwargs):
            calls.append((name,args,kwargs))
            if name=='predict' and len(args)==1 and type(args[0]) is dict and set(args[0])=={'observation','tools'} and not kwargs:
                return stock(args[0]['observation'],args[0]['tools'])
            return sentinel
    first,other=Client(),Client()
    attach_catalog(first)
    assert not hasattr(other.serialize_request,'reuses_tool_catalog')
    request={'observation':obs,'tools':tools}
    assert wire(first.serialize_request('predict',request))==wire(stock(obs,tools)) and calls==[]
    previous=stock(obs,tools)
    tests=[('echo',(request,),{}),('predict',(previous,),{}),('predict',(obs,tools),{}),
           ('predict',(dict(request,feature='new'),),{}),('predict',(request,),{'option':'hello'})]
    for name,args,kw in tests:
        assert first.serialize_request(name,*args,**kw) is sentinel
        assert calls[-1]==(name,args,kw)
    fallback={'observation':obs,'tools':tuple(tools)}
    assert wire(first.serialize_request('predict',fallback))==wire(stock(obs,tuple(tools)))
    assert calls[-1]==('predict',(fallback,),{})
    def submit(index):
        edited=deepcopy(tools)
        edited[0]['description']+=str(index%4)
        changed={'observation':dict(obs,frame=obs['frame']+4*index),'tools':edited}
        actual=first.serialize_request('predict',changed)
        assert wire(actual)==wire(stock(changed['observation'],edited))
        return sha256(wire(actual)).hexdigest()
    with ThreadPoolExecutor(max_workers=4) as pool:
        assert len(set(pool.map(submit,range(48))))==48
    print('Passed ordinary, unchanged-client and catalog fallbacks, 5 forwarded shapes, and 48 concurrent requests.')

if __name__=='__main__':exercise(*map(Path,sys.argv[1:]))
