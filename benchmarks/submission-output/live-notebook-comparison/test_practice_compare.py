from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Event
import unittest

from practice_compare import LiveComparison


class Request:
    def __init__(self, body=b'whole organizer request'):
        self.body = body

    def SerializeToString(self, *, deterministic):
        assert deterministic
        return self.body


SKIP = dict(tool='skip', params={})


class ComparisonTests(unittest.TestCase):
    def setUp(self):
        location = TemporaryDirectory()
        self.addCleanup(location.cleanup)
        self.root = Path(location.name)
        self.request = Request()

    def observe(self, worker, frame, reply=SKIP, game='maze'):
        worker.observe(game, {'frame': frame, 'image': b'original jpeg'}, self.request, reply)

    def rows(self):
        return [json.loads(row) for row in (self.root/'turns.jsonl').read_text().splitlines()]

    def test_preserves_request_order_and_compares_actions_semantically(self):
        sent = []
        def secondary(request):
            sent.append(request)
            return dict(tool='click', params=dict(y=2, x=1), meta={'timing': 321})
        worker = LiveComparison(self.root, secondary)
        worker.start()
        for frame in (4, 8):
            self.observe(worker, frame, dict(tool='click', params=dict(x=1, y=2)))
        report = worker.finish(1, lambda: None)
        self.assertEqual(report['status'], 'matched_observations')
        self.assertEqual(report['matched_prefix'], 2)
        self.assertEqual(sent, [self.request, self.request])
        self.assertEqual([r['frame'] for r in self.rows()], [4, 8])
        self.assertEqual(self.rows()[0]['request_sha256'], sha256(self.request.body).hexdigest())

    def test_different_typed_parameter_saves_only_first_difference(self):
        worker = LiveComparison(self.root, lambda request: dict(tool='click',params={'x': True}))
        for frame in (4, 8):
            self.observe(worker, frame, dict(tool='click',params={'x': 1}))
        worker.start()
        report = worker.finish(1, lambda: None)
        self.assertEqual((report['matched_prefix'], report['first_stop']['frame']), (0, 4))
        self.assertEqual(report['status'], 'different_action')
        self.assertEqual((self.root/'difference.jpg').read_bytes(), b'original jpeg')
        self.assertEqual(len(self.rows()), 1)

    def test_participant_callback_error_is_not_an_agreement_to_skip(self):
        worker = LiveComparison(self.root, lambda _: dict(**SKIP, meta={'error':'callback failed'}))
        self.observe(worker, 4)
        worker.start()
        report = worker.finish(1, lambda: None)
        self.assertEqual(report['status'], 'secondary_error')
        self.assertIn('callback failed', report['first_stop']['detail'])

    def test_saturation_preserves_eligible_prefix(self):
        active, release = Event(), Event()
        def slow(request):
            active.set()
            if not release.wait(2):
                raise TimeoutError('test did not unblock')
            return SKIP
        worker = LiveComparison(self.root, slow, capacity=1)
        worker.start()
        self.observe(worker, 4)
        self.assertTrue(active.wait(1))
        for frame in (8, 12, 16):
            self.observe(worker, frame)
        release.set()
        report = worker.finish(1, lambda: None)
        self.assertEqual([report[k] for k in ('status','matched_prefix','observed')], ['queue_full',2,4])
        self.assertEqual(report['first_stop']['frame'], 12)

    def test_earlier_difference_precedes_saturation(self):
        worker = LiveComparison(self.root, lambda _: dict(tool='click', params={}), capacity=1)
        self.observe(worker, 4)
        self.observe(worker, 8)
        worker.start()
        self.assertEqual(worker.finish(1, lambda: None)['first_stop']['frame'], 4)
        self.assertEqual(len(self.rows()), 1)

    def test_duplicate_frame_stops_before_duplicate_can_be_compared(self):
        worker = LiveComparison(self.root, lambda _: SKIP)
        for frame in (4,8,8,12):
            self.observe(worker, frame)
        worker.start()
        report = worker.finish(1, lambda: None)
        self.assertEqual((report['status'],report['matched_prefix']), ('repeated_observation',2))

    def test_empty_run_does_not_qualify(self):
        worker = LiveComparison(self.root, lambda _: SKIP)
        worker.start()
        self.assertEqual(worker.finish(1, lambda: None)['status'], 'no_observations')

    def test_shutdown_closes_blocked_client(self):
        active, closed = Event(), Event()
        def blocked(request):
            active.set()
            closed.wait(2)
            return SKIP
        worker = LiveComparison(self.root, blocked)
        worker.start()
        self.observe(worker, 4)
        self.assertTrue(active.wait(1))
        report = worker.finish(0, closed.set)
        self.assertEqual(report['status'], 'secondary_shutdown_timeout')
        self.assertFalse(worker.worker.is_alive())
