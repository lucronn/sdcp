"""Compare two notebook servers on one organizer camera without issuing secondary controls."""
from contextlib import contextmanager
from hashlib import sha256
import json
from queue import Empty, Full, Queue
from threading import Event, Thread


def action(reply):
    if not isinstance(reply, dict) or not isinstance(reply.get('tool'), str) or not isinstance(reply.get('params'), dict):
        raise ValueError('Malformed participant action')
    if 'error' in (reply.get('meta') or {}):
        raise ValueError('Participant callback error: ' + str(reply['meta']['error']))
    return {'tool': reply['tool'], 'params': reply['params']}


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False)


class LiveComparison:
    def __init__(self, directory, send, *, capacity=4):
        if capacity < 1:
            raise ValueError('The comparison queue needs at least one slot')
        self.directory = directory
        self.send = send
        self.pending = Queue(maxsize=capacity)
        self.finished = Event()
        self.cancel = Event()
        self.cutoff = None
        self.difference = None
        self.observed = 0
        self.matched = 0
        self.episodes = set()
        self.previous = None
        self.worker = Thread(target=self._consume, name='compare-notebook', daemon=True)

    def start(self):
        self.worker.start()

    def stop_at(self, game, frame, reason, detail=None):
        if self.cutoff is None:
            self.cutoff = dict(game=game, frame=frame, reason=reason, detail=detail)

    def observe(self, game, packet, request, reply):
        self.observed += 1
        if self.cutoff is not None or self.difference is not None:
            return
        frame = packet['frame']
        if self.previous is not None:
            old_game, old_frame = self.previous
            if (game == old_game and frame <= old_frame) or (game != old_game and game in self.episodes):
                self.stop_at(game, frame, 'repeated_observation')
                return
        self.previous = game, frame
        self.episodes.add(game)
        try:
            self.pending.put_nowait((game, frame, packet['image'], request, reply))
        except Full:
            self.stop_at(game, frame, 'queue_full')

    def _compare(self, game, frame, jpeg, request, primary, log):
        row = dict(game=game, frame=frame, image_sha256=sha256(jpeg).hexdigest(),
                   request_sha256=sha256(request.SerializeToString(deterministic=True)).hexdigest())
        try:
            row['driver'] = action(primary)
        except ValueError as error:
            row.update(reason='driver_error', detail=str(error))
        else:
            try:
                row['comparison'] = action(self.send(request))
                if canonical(row['driver']) != canonical(row['comparison']):
                    row['reason'] = 'different_action'
            except Exception as error:
                row.update(reason='secondary_error', detail=str(error))
        log.write(json.dumps(row, allow_nan=False, separators=(',', ':')) + '\n')
        log.flush()
        if 'reason' in row:
            self.difference = row
            if row['reason'] == 'different_action':
                (self.directory / 'difference.jpg').write_bytes(jpeg)
        else:
            self.matched += 1

    def _consume(self):
        current = {}
        try:
            with (self.directory / 'turns.jsonl').open('x', encoding='utf-8') as log:
                while not self.cancel.is_set():
                    try:
                        item = self.pending.get(timeout=.05)
                    except Empty:
                        if self.finished.is_set() and self.pending.empty():
                            break
                        continue
                    current = dict(game=item[0], frame=item[1])
                    self._compare(*item, log)
                    if self.difference is not None:
                        break
        except Exception as error:
            self.difference = dict(**current, reason='comparison_error', detail=str(error))

    def finish(self, wait, close):
        self.finished.set()
        self.worker.join(timeout=wait)
        if self.worker.is_alive():
            self.cancel.set()
            self.stop_at(None, None, 'secondary_shutdown_timeout')
        close()
        self.worker.join(timeout=2)
        stop = self.difference or self.cutoff
        if stop is None and self.matched != self.observed:
            stop = dict(reason='missing_comparisons')
        if stop is None and not self.observed:
            stop = dict(reason='no_observations')
        status = 'matched_observations' if stop is None else stop['reason']
        return dict(status=status, observed=self.observed, matched_prefix=self.matched, first_stop=stop,
                    max_queued_requests=self.pending.maxsize)


@contextmanager
def compare_server(directory, env, driver_sha, host_process, serve_command):
    from kaggle_evaluation.core.relay import Client
    from kaggle_evaluation.gga_gateway import DECISION_LIMIT_S

    directory.mkdir()
    destination = directory/'comparison.json'
    report = dict(driver_notebook=driver_sha, scope='delivered observations before first disagreement')
    def save():
        part = destination.with_suffix('.tmp')
        part.write_text(json.dumps(report, indent=2, allow_nan=False)+'\n')
        part.replace(destination)
    try:
        with host_process(serve_command, directory, env) as (port, fingerprint):
            report['comparison_notebook'] = fingerprint
            client = Client('127.0.0.1', ports=[port])
            try:
                if client.send('predict', {'ping': True}) != {'ready': True}:
                    raise RuntimeError('Secondary notebook did not answer the organizer readiness check')
                client.endpoint_deadline_seconds = DECISION_LIMIT_S
                comparison = LiveComparison(directory, lambda request: client.send('predict', request))
                comparison.start()
                try:
                    yield comparison
                finally:
                    report.update(comparison.finish(DECISION_LIMIT_S + 1, client.close))
            finally:
                client.close()
    except BaseException as error:
        report['run_error'] = type(error).__name__ + ': ' + str(error)
        if 'status' not in report:
            report['status'] = 'startup_error'
        elif report['status'] == 'matched_observations':
            report['status'] = 'interrupted'
        raise
    finally:
        save()
