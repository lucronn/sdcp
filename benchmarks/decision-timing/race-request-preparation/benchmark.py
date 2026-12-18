"""Rebuild recorded public requests and time the stock and reusable builders."""
from copy import deepcopy
import gzip
from hashlib import sha256
import json
from pathlib import Path
import sys
from time import thread_time_ns


def wire(message):
    return message.SerializeToString(deterministic=True)


def opened(path):
    from builder import proto, serialization
    raw = gzip.decompress(path.read_bytes())
    request = proto.KaggleEvaluationRequest.FromString(raw)
    assert request.name == 'predict' and len(request.args) == 1 and not request.kwargs
    argument = serialization.deserialize(request.args[0])
    assert set(argument) == {'observation', 'tools'}
    assert argument['observation']['frame'] == int(path.name.split('.')[0])
    return raw, argument['observation'], argument['tools']


def controls(observation, real_tools):
    from builder import RequestBuilder, stock
    cache = RequestBuilder()
    results = []
    tools = deepcopy(real_tools)
    previous = None
    previous_bytes = None

    def check(label, obs, value):
        nonlocal previous, previous_bytes
        actual = cache.build(obs, value)
        encoded = wire(actual)
        assert encoded == wire(stock(obs, value)), label
        if previous is not None:
            assert wire(previous) == previous_bytes, label
        previous, previous_bytes = actual, encoded
        results.append([label, sha256(encoded).hexdigest()])
        return actual

    check('initial', observation, tools)
    check('separate identical content', observation, deepcopy(tools))
    tools[0]['description'] += ' during replay'
    check('description edited in place', observation, tools)
    tools[0]['parameters']['replay_control'] = [True]
    check('nested bool', observation, tools)
    tools[0]['parameters']['replay_control'][0] = 1
    check('nested int', observation, tools)
    tools[0]['parameters']['replay_control'][0] = 1.0
    check('nested float', observation, tools)
    tools.reverse()
    check('tool order reversed', observation, tools)
    check('changed observation', dict(observation, frame=observation['frame']+4), tools)
    check('empty catalog', observation, [])
    check('tuple fallback', observation, tuple(tools))
    check('nested bytes fallback', observation, [{'parameters': {'sample': b'ordinary bytes'}}])
    check('restored original', observation, real_tools)
    altered = cache.build(observation, real_tools)
    altered.ClearField('args')
    check('returned message is independent', observation, real_tools)
    assert len({digest for _,digest in results[2:7]}) == 5
    return results


def main(official, fields, dest):
    sys.path.insert(0,str(official))
    from builder import RequestBuilder, stock
    from kaggle_evaluation.core.serialization import serialize
    paths = sorted(fields.glob('*.pb.gz'),key=lambda p:int(p.name.split('.')[0]))
    cases = [opened(p) for p in paths]
    assert len(cases) >= 2
    controls_checked = controls(cases[0][1],cases[0][2])
    results = []
    for repeat in range(9):
        row = {}
        for name in (('stock','reuse') if repeat%2 == 0 else ('reuse','stock')):
            build = stock if name == 'stock' else RequestBuilder().build
            readings = []
            for expected,obs,tools in cases:
                start = thread_time_ns()
                message = build(obs,tools)
                cpu = thread_time_ns()-start
                encoded = wire(message)
                assert cpu > 0 and encoded == expected, (name,obs['frame'])
                readings.append([obs['frame'],cpu,sha256(encoded).hexdigest()])
            row[name] = readings
        results.append(row)
    dest.write_bytes(gzip.compress(json.dumps(dict(
        controls=controls_checked,samples=results,
        images={obs['frame']:sha256(obs['image']).hexdigest() for _,obs,_ in cases},
        catalogs={obs['frame']:sha256(wire(serialize(tools))).hexdigest() for _,obs,tools in cases},
        source={name:sha256(Path(__file__).with_name(name).read_bytes()).hexdigest()
                for name in ('builder.py','benchmark.py')}),separators=(',',':')).encode(),mtime=0))
    print(len(cases),'original messages reproduced in nine paired passes;',
          len(controls_checked),'catalog and ownership checks',flush=True)

if __name__ == '__main__':
    main(*map(Path,sys.argv[1:]))
