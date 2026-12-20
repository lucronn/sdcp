"""Time the original participant callback during local organizer practice."""
from contextlib import contextmanager, nullcontext
import json
from tempfile import NamedTemporaryFile
from pathlib import Path
from time import get_clock_info, perf_counter_ns, thread_time_ns
from types import SimpleNamespace
from uuid import UUID, uuid4


def clock_domain():
    info = get_clock_info('perf_counter')
    if not info.monotonic:
        raise ValueError('Practice requires a monotonic elapsed clock')
    return info.implementation


def new_clock():
    return {'session': uuid4().hex, 'implementation': clock_domain()}


def local_session(clock):
    session = clock['session']
    if clock['implementation'] != clock_domain() or not isinstance(session, str) or UUID(session).hex != session:
        raise ValueError('Notebook and gateway require a common local practice clock')
    return session


@contextmanager
def text_writer(path, session):
    from practice_clock_file import timing_event
    with path.open('x', encoding='utf-8', buffering=1) as events:
        def record(frame, seconds, ok, started, ended, cpu_ns):
            event = timing_event(frame, seconds, ok, started, ended, cpu_ns, session)
            events.write(json.dumps(event) + '\n')
        yield record


@contextmanager
def time_agent_calls(server, path, *, session=None, mapped=False, gc_path=None):
    from practice_clock_file import mapped_writer
    load_agent = server._load_agent
    writer = mapped_writer if mapped else text_writer
    observer = nullcontext()
    if gc_path is not None:
        from practice_gc import decision_collections
        observer = decision_collections(gc_path, session)
    with writer(path, session) as record, observer as collections:
        def load_timed_agent(*args, **kwargs):
            agent = load_agent(*args, **kwargs)

            def step(obs, tools):
                frame, seconds = obs.frame, obs.elapsed_s
                ok = False
                previous = collections.begin() if collections is not None else None
                started = perf_counter_ns()
                cpu = thread_time_ns()
                try:
                    reply = agent.step(obs, tools)
                    ok = True
                    return reply
                finally:
                    cpu_ns = thread_time_ns() - cpu
                    ended = perf_counter_ns()
                    if collections is not None:
                        collections.finish(previous, frame, seconds, ok, started, ended)
                    record(frame, seconds, ok, started, ended, cpu_ns)

            return SimpleNamespace(step=step)

        server._load_agent = load_timed_agent
        try:
            yield
        finally:
            server._load_agent = load_agent


def reply_intervals(turn, event, expected_session):
    gateway = turn.get('gateway_clock')
    agent = event.get('agent_clock')
    if 'gateway_clock' not in turn and 'agent_clock' not in event and expected_session is None:
        return None
    if not isinstance(gateway, dict) or not isinstance(agent, dict):
        raise ValueError('Incomplete gateway and agent clocks')
    session = gateway.get('session')
    if not session or session != agent.get('session') or (expected_session is not None and session != expected_session):
        raise ValueError('Clocks belong to different practice runs')
    marks = (gateway.get('request_start_ns'), gateway.get('request_ready_ns'),
             agent.get('start_ns'), agent.get('end_ns'), gateway.get('reply_ns'))
    cpu = gateway.get('preparation_cpu_ns')
    if any(type(stamp) is not int or stamp < 0 for stamp in (*marks, cpu)):
        raise ValueError('Invalid practice timestamp')
    totals = [b - a for a, b in zip(marks, marks[1:])]
    elapsed = marks[-1] - marks[0]
    if min(totals) < 0 or totals[2] != event['agent_wall_ns'] or abs(elapsed-round(turn['relay_ms']*1_000_000)) > 500:
        raise ValueError('Practice clocks disagree with the measured reply')
    return dict(zip(('prepare_ns', 'ready_to_agent_ns', 'agent_ns', 'agent_to_return_ns'), totals),
                elapsed_ns=elapsed, preparation_cpu_ns=cpu)


def following_gap(turn, following):
    from practice_grid import gap_evidence

    cadence = turn.get('grid_frames')
    if type(cadence) is not int or cadence <= 0 or following.get('grid_frames') != cadence:
        return None
    start, end = turn['frame'], following['frame']
    if start % cadence or end % cadence or end - start <= cadence:
        return None
    return dict(first=start+cadence, last=end-cadence, count=(end-start)//cadence-1,
                receipt=following.get('previous'), accounting=gap_evidence(turn, following, cadence))


def reconcile_calls(events, folder, *, expected_session=None):
    """Consume only this completed episode; the server flushes before returning each reply."""
    target = folder / 'decision-timings.jsonl'
    temporary = None
    previous = -1
    pending = None
    last_session = None
    last_end = None
    observed_format = None
    gaps = 0
    gap_replies = 0
    longest = []
    pairs = 0
    try:
        with (folder/'turns.jsonl').open(encoding='utf-8') as turns, NamedTemporaryFile(
            mode='w', dir=folder, prefix='.decision-timings-', delete=False, encoding='utf-8'
        ) as out:
            temporary = Path(out.name)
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
                row = dict(event, relay_ms=turn['relay_ms'])
                intervals = reply_intervals(turn, event, expected_session)
                current_format = intervals is not None
                if observed_format is not None and current_format != observed_format:
                    raise ValueError('Mixed timing formats in one game')
                observed_format = current_format
                if current_format:
                    gateway = turn['gateway_clock']
                    if last_end is not None and (gateway['session'] != last_session or gateway['request_start_ns'] < last_end):
                        raise ValueError('Overlapping exchanges or mixed practice runs')
                    last_session, last_end = gateway['session'], gateway['reply_ns']
                    row['intervals'] = intervals
                if pending is not None:
                    previous_turn, previous_row = pending
                    if current_format:
                        gap = following_gap(previous_turn, turn)
                        if gap:
                            previous_row['following_gap'] = gap
                            gaps += gap['count']
                            gap_replies += 1
                            longest.append(dict(
                                frame=previous_row['frame'], next_frame=frame,
                                first_missing=gap['first'], last_missing=gap['last'],
                                missed=gap['count'], intervals=previous_row['intervals'],
                                agent_thread_cpu_ns=previous_row['agent_thread_cpu_ns'],
                            ))
                            longest.sort(key=lambda item: -item['intervals']['elapsed_ns'])
                            del longest[8:]
                    out.write(json.dumps(previous_row, separators=(',', ':')) + '\n')
                pending = turn, row
                previous = frame
                pairs += 1
            if events.readline():
                raise ValueError('Extra agent timing after the gateway episode')
            if not pairs:
                raise ValueError('Empty decision timing episode')
            out.write(json.dumps(pending[1], separators=(',', ':')) + '\n')
        temporary.replace(target)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)
    result = {'file': target.name, 'paired_calls': pairs}
    if observed_format:
        result.update(clock_session=last_session, bounded_missing_frames=gaps,
                      gap_replies=gap_replies, longest_gap_replies=longest)
    return result
