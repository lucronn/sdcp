"""Time the original participant callback during local organizer practice."""
from contextlib import contextmanager
import json
from time import perf_counter_ns, thread_time_ns
from types import SimpleNamespace


@contextmanager
def time_agent_calls(server, path):
    load_agent = server._load_agent
    with path.open('x', encoding='utf-8', buffering=1) as events:
        def load_timed_agent(*args, **kwargs):
            agent = load_agent(*args, **kwargs)

            def step(obs, tools):
                frame, seconds = obs.frame, obs.elapsed_s
                ok = False
                started = perf_counter_ns()
                cpu = thread_time_ns()
                try:
                    reply = agent.step(obs, tools)
                    ok = True
                    return reply
                finally:
                    cpu_ns = thread_time_ns() - cpu
                    wall_ns = perf_counter_ns() - started
                    events.write(json.dumps(dict(frame=frame, seconds=seconds, ok=ok,
                                                 agent_wall_ns=wall_ns, agent_thread_cpu_ns=cpu_ns)) + '\n')

            return SimpleNamespace(step=step)

        server._load_agent = load_timed_agent
        try:
            yield
        finally:
            server._load_agent = load_agent


def reconcile_calls(events, folder):
    """Consume only this completed episode; the server flushes before returning each reply."""
    target = folder / 'decision-timings.jsonl'
    temporary = target.with_suffix('.tmp')
    previous = -1
    pairs = 0
    try:
        with (folder/'turns.jsonl').open(encoding='utf-8') as turns, temporary.open('x', encoding='utf-8') as out:
            for line in turns:
                turn = json.loads(line)
                event_line = events.readline()
                if not event_line:
                    raise ValueError(f"Missing agent timing for frame {turn['frame']}")
                event = json.loads(event_line)
                frame = turn['frame']
                if frame <= previous or (frame, turn['seconds']) != (event['frame'], event['seconds']):
                    raise ValueError(f'Agent timing disagrees with gateway frame {frame}')
                if not 0 <= event['agent_wall_ns'] <= round(turn['relay_ms'] * 1_000_000) + 500:
                    raise ValueError(f'Agent wall time outside gateway relay at frame {frame}')
                if event['agent_thread_cpu_ns'] < 0 or type(event['ok']) is not bool:
                    raise ValueError(f'Invalid agent timing at frame {frame}')
                out.write(json.dumps(dict(event, relay_ms=turn['relay_ms']), separators=(',', ':')) + '\n')
                previous = frame
                pairs += 1
            if events.readline():
                raise ValueError('Extra agent timing after the gateway episode')
            if not pairs:
                raise ValueError('Empty decision timing episode')
        temporary.replace(target)
    finally:
        temporary.unlink(missing_ok=True)
    return {'file': target.name, 'paired_calls': pairs}
