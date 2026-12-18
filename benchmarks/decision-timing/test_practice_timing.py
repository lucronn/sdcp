import io
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest

from practice_timing import reconcile_calls, time_agent_calls


class PracticeTimingTests(unittest.TestCase):
    def test_real_callback_result_and_exception_are_forwarded(self):
        action = object()
        error = LookupError('unreadable')
        calls = []

        class Participant:
            def step(self, obs, tools):
                calls.append((obs.frame, tools))
                if obs.frame == 8:
                    raise error
                return action

        server = SimpleNamespace(_load_agent=Participant)
        with TemporaryDirectory() as directory:
            path = Path(directory)/'calls.jsonl'
            with time_agent_calls(server, path):
                participant = server._load_agent()
                self.assertIs(participant.step(SimpleNamespace(frame=4, elapsed_s=.2), ['a']), action)
                with self.assertRaises(LookupError) as raised:
                    participant.step(SimpleNamespace(frame=8, elapsed_s=.4), [])
                self.assertIs(raised.exception, error)
                events = [json.loads(line) for line in path.read_text().splitlines()]
            self.assertIs(server._load_agent, Participant)
            self.assertEqual(calls, [(4, ['a']), (8, [])])
            self.assertEqual([(e['frame'], e['seconds'], e['ok']) for e in events], [(4,.2,True),(8,.4,False)])
            self.assertTrue(all(e['agent_wall_ns'] >= 0 and e['agent_thread_cpu_ns'] >= 0 for e in events))

    def test_each_attempt_can_restart_and_skip_grid_frames(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            raw = root/'events'
            with raw.open('w', buffering=1) as writer, raw.open() as reader:
                for game, frames in [('a', [4, 12]), ('b', [4, 8]), ('retry', [4])]:
                    folder = root/game
                    folder.mkdir()
                    turns = []
                    for frame in frames:
                        writer.write(self.event(frame) + '\n')
                        turns.append(json.dumps(dict(frame=frame, seconds=frame/20, relay_ms=.003)))
                    (folder/'turns.jsonl').write_text('\n'.join(turns)+'\n')
                    result = reconcile_calls(reader, folder)
                    joined = [json.loads(s) for s in (folder/result['file']).read_text().splitlines()]
                    self.assertEqual(result['paired_calls'], len(frames))
                    self.assertEqual([r['frame'] for r in joined], frames)
                    self.assertTrue(all(r['relay_ms']==.003 for r in joined))

    @staticmethod
    def event(frame, **kwargs):
        return json.dumps(dict(dict(frame=frame, seconds=frame/20, ok=True, agent_wall_ns=2000,
                                    agent_thread_cpu_ns=1400), **kwargs))

    def test_incomplete_and_ambiguous_pairs_never_publish(self):
        bad = [[], [self.event(8)], [self.event(4,seconds=.3)], [self.event(4), self.event(8)],
               [self.event(4, agent_wall_ns=3600)], [self.event(4, agent_thread_cpu_ns=-1)]]
        with TemporaryDirectory() as directory:
            root = Path(directory)
            turn = json.dumps(dict(frame=4, seconds=.2, relay_ms=.003))+'\n'
            (root/'turns.jsonl').write_text(turn)
            for events in bad:
                with self.subTest(events=events), self.assertRaises(ValueError):
                    reconcile_calls(io.StringIO('\n'.join(events)), root)
                self.assertFalse((root/'decision-timings.jsonl').exists())
                self.assertFalse((root/'decision-timings.tmp').exists())
            (root/'turns.jsonl').write_text(turn*2)
            with self.assertRaises(ValueError):
                reconcile_calls(io.StringIO((self.event(4)+'\n')*2), root)
