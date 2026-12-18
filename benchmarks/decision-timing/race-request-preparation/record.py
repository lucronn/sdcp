"""Time the organizer's original serializer while a public practice game is running."""
import argparse
from contextlib import contextmanager
from functools import wraps
import gc
import gzip
import hashlib
import json
from pathlib import Path
import sys
import threading
import time


def stamp():
    return (time.perf_counter_ns(), time.thread_time_ns())


@contextmanager
def capture(folder):
    from kaggle_evaluation import gga_gateway
    from kaggle_evaluation.core import relay, serialization

    stock_request = gga_gateway.GGAGateway._observation_request
    stock_field = serialization.serialize
    # The relay retains the original top-level callable. Only the serializer's
    # nested calls visit our field wrapper.
    assert relay.serialize is stock_field
    state = threading.local()
    owner = threading.get_ident()
    records, collections, samples = [], [], {}
    longest = None
    pending_gc = None

    def collecting(phase, info):
        nonlocal pending_gc
        if threading.get_ident() != owner:
            return
        if phase == 'start':
            pending_gc = (info['generation'], stamp())
        elif pending_gc is not None:
            generation, start = pending_gc
            assert generation == info['generation']
            collections.append([generation, start, stamp()])
            pending_gc = None

    @wraps(stock_field)
    def field(value):
        level = getattr(state, 'level', None)
        if level is None:
            return stock_field(value)
        name, expected = next(level)
        if value is not expected:
            raise RuntimeError('The organizer visited a different field')
        child = iter(value.items()) if name == 'observation' and level is state.outer else None
        state.level = child
        start = stamp()
        try:
            return stock_field(value)
        finally:
            end = stamp()
            state.level = level
            if child is not None and next(child, None) is not None:
                raise RuntimeError('Missing observation field')
            state.fields.append([name, start, end])

    @wraps(stock_request)
    def request(self, obs, tools):
        nonlocal longest
        assert threading.get_ident() == owner and getattr(state, 'level', None) is None
        state.outer = iter((('observation', obs), ('tools', tools)))
        state.level = state.outer
        state.fields = []
        start = stamp()
        try:
            message = stock_request(self, obs, tools)
        finally:
            end = stamp()
            state.level = None
        if next(state.outer, None) is not None:
            raise RuntimeError('Missing top-level field')
        assert obs['info']['game_id'] == 'off_line'
        frame = obs['frame']
        records.append(dict(frame=frame, seconds=obs['elapsed_s'],
                            image_sha256=hashlib.sha256(obs['image']).hexdigest(),
                            image_bytes=len(obs['image']),
                            frames_bytes=sum(len(image) for _,image in obs['frames']),
                            history_bytes=sum(len(image) for _,image in obs['history']),
                            order=list(obs),start=start,end=end,fields=state.fields))
        if (len(records)-1) % 20 == 0:
            samples[frame] = message
        elapsed = end[0]-start[0]
        if longest is None or elapsed > longest[0]:
            longest = (elapsed, frame, message)
        return message

    gc.callbacks.append(collecting)
    gga_gateway.GGAGateway._observation_request = request
    serialization.serialize = field
    try:
        yield
    finally:
        serialization.serialize = stock_field
        gga_gateway.GGAGateway._observation_request = stock_request
        gc.callbacks.remove(collecting)
        if longest is not None:
            samples[longest[1]] = longest[2]
        folder.mkdir()
        def save(name, value):
            (folder/name).write_bytes(gzip.compress(json.dumps(value,separators=(',',':')).encode(),mtime=0))
        save('requests.json.gz', records)
        save('collections.json.gz', collections)
        for frame, message in sorted(samples.items()):
            wire = message.SerializeToString(deterministic=True)
            (folder/f'{frame}.pb.gz').write_bytes(gzip.compress(wire,mtime=0))
        modules = (gga_gateway, serialization, relay)
        (folder/'runtime.json').write_text(json.dumps(dict(
            python=sys.version,clock=time.get_clock_info('perf_counter').implementation,
            modules={m.__name__:hashlib.sha256(Path(m.__file__).read_bytes()).hexdigest() for m in modules},
            GC_threshold=gc.get_threshold()),indent=2)+'\n')


def main(project, official, notebook, output):
    sys.path[:0] = [str(project), str(official)]
    import practice_notebook
    run = practice_notebook.run_games

    def timed(*args, **kwargs):
        with capture(output.with_name(output.name+'-fields')):
            return run(*args, **kwargs)

    practice_notebook.run_games = timed
    options = argparse.Namespace(notebook=notebook, output=output, games='off_line',
                                 minutes=1, hash_frames=True, profile_decisions=True,
                                 cave_digs=False, maze_motion=False, practice_date=None)
    try:
        practice_notebook.practice(options, official)
    finally:
        practice_notebook.run_games = run

if __name__ == '__main__':
    main(*map(Path, sys.argv[1:]))
