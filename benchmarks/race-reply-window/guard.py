"""Reconcile a pending road command against the current participant observation."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import sys
import time

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE.parent / 'four-games'))
from road_pixels import track_image
from race_score import read_race_score


def screen(jpeg):
    try:
        return read_race_score(track_image(jpeg, expected_size=(640, 640)))
    except (OSError, ValueError, TypeError):
        return 'unknown', None


def steering(action):
    tool, params = action
    if tool != 'sequence':
        return False
    keys = {k for step in params['steps'] for k in step['keys']}
    return 'Space' not in keys and bool(keys.intersection({'ArrowLeft','ArrowRight','ArrowUp','ArrowDown'}))


def finish_score(frame, image, strip):
    if len(strip) < 2:
        return None
    (earlier, a), (later, b) = strip[-2:]
    if (earlier, later) != (frame-1, frame) or b != image:
        return None
    mode, points = screen(b)
    if mode == 'menu' and points is not None and screen(a) == (mode, points):
        return points
    return None


def should_expire(source_screen, action, score):
    return (source_screen[0] == 'racing' and source_screen[1] is not None and
            steering(action) and score is not None)


class PendingDriver:
    """One model request at a time. Each step reads only its own public packet."""
    def __init__(self, decide, make_action, *, guard, limit=30):
        self.decide = decide
        self.make_action = make_action
        self.guard = guard
        self.limit = limit
        self.pool = ThreadPoolExecutor(max_workers=1)
        self.pending = None
        self.source = None
        self.requests = 0
        self.event = {}
        self.completed = []

    def _ask(self, obs):
        self.requests += 1
        source = self.source = dict(id=self.requests, frame=obs.frame, screen=screen(obs.image),
                                    dispatch_ns=time.monotonic_ns())
        # Capture precisely the arguments delivered to this callback.
        jpeg, keys, program = obs.image, list(obs.held['keys']), list(obs.program)
        def call():
            move, detail = self.decide(jpeg, source['frame'], keys, program)
            return dict(**source, ready_ns=time.monotonic_ns(), move=[move.tool,move.params], model=detail)
        self.pending = self.pool.submit(call)
        self.event['asked'] = source['id']

    def step(self, obs, tools):
        self.event = {}
        if obs.frame <= 8:
            self.event['kind'] = 'shared-start'
            return self.make_action('press_key', {'key':'Space'})
        if self.pending is not None and self.pending.done():
            answer = self.pending.result()
            self.pending = None
            strip = [(round(t*obs.info['fps']), img) for t,img in obs.frames[-2:]]
            score = finish_score(obs.frame, obs.image, strip)
            stale = should_expire(answer['screen'], answer['move'], score)
            expired = self.guard and stale
            self.completed.append(answer)
            self.event.update(kind='expired' if expired else 'forwarded', finished=answer['id'],
                              screen_score=score, eligible_to_expire=stale)
            if not expired:
                return self.make_action(*answer['move'])
        if self.pending is None and self.requests < self.limit:
            self._ask(obs)
        self.event.setdefault('kind','poll')
        return self.make_action('skip', {})

    def close(self):
        try:
            if self.pending is not None:
                self.completed.append(self.pending.result())
        finally:
            self.pool.shutdown(wait=True)
