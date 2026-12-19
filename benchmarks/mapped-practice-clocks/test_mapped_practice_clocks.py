import io
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from uuid import uuid4

from practice_clock_file import (
    EMPTY,
    HEADER,
    RECORD,
    MappedTimingReader,
    mapped_events,
    mapped_writer,
)
from practice_timing import reconcile_calls, time_agent_calls


class MappedClockTests(unittest.TestCase):
    def setUp(self):
        self.tmp = TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.folder = Path(self.tmp.name)
        self.path = self.folder / "agent-timings.bin"
        self.session = uuid4().hex

    def test_cross_chunk_while_live_and_restart_frame_on_next_episode(self):
        with (
            mapped_writer(self.path, self.session, slots=2) as save,
            mapped_events(self.folder, self.session) as events,
        ):
            for attempt in range(3):
                folder = self.folder / str(attempt)
                folder.mkdir()
                turns = []
                for frame in (4, 8):
                    start = 10000 * (attempt + 1) + frame * 100
                    save(frame, frame / 20, True, start + 20, start + 60, 29)
                    turns.append(
                        dict(
                            frame=frame,
                            seconds=frame / 20,
                            relay_ms=0.0001,
                            gateway_clock={
                                "session": self.session,
                                "request_start_ns": start,
                                "request_ready_ns": start + 10,
                                "reply_ns": start + 100,
                                "preparation_cpu_ns": 7,
                            },
                        )
                    )
                (folder / "turns.jsonl").write_text(
                    "".join(json.dumps(r) + "\n" for r in turns)
                )
                result = reconcile_calls(events, folder, expected_session=self.session)
                self.assertEqual(result["paired_calls"], 2)
                self.assertEqual(events.readline(), "")
                joined = [
                    json.loads(line)
                    for line in (folder / "decision-timings.jsonl")
                    .read_text()
                    .splitlines()
                ]
                self.assertEqual([r["frame"] for r in joined], [4, 8])
                self.assertTrue(
                    all(
                        r["agent_wall_ns"] == 40 and r["agent_thread_cpu_ns"] == 29
                        for r in joined
                    )
                )
        exported = (self.folder / "agent-timings.jsonl").read_text().splitlines()
        self.assertEqual(len(exported), 6)

    def test_original_action_and_exception_are_forwarded(self):
        error, action = LookupError("no picture"), object()

        class Player:
            def step(self, obs, tools):
                if obs.frame == 8:
                    raise error
                return action

        server = SimpleNamespace(_load_agent=Player)
        with time_agent_calls(server, self.path, session=self.session, mapped=True):
            agent = server._load_agent()
            self.assertIs(
                agent.step(SimpleNamespace(frame=4, elapsed_s=0.2), []), action
            )
            with self.assertRaises(LookupError) as crash:
                agent.step(SimpleNamespace(frame=8, elapsed_s=0.4), [])
            self.assertIs(crash.exception, error)
            with mapped_events(self.folder, self.session) as events:
                self.assertEqual(
                    [json.loads(events.readline())["ok"] for _ in range(2)],
                    [True, False],
                )
        self.assertIs(server._load_agent, Player)

    def test_damage_and_wrong_session_never_become_clock_events(self):
        with mapped_writer(self.path, self.session, slots=2) as save:
            save(4, 0.2, True, 30, 40, 9)
        data = self.path.read_bytes()
        start = HEADER.size
        with self.assertRaisesRegex(ValueError, "session"):
            MappedTimingReader(io.BytesIO(data), io.StringIO(), uuid4().hex)
        for bad in (
            data[: start + 4],
            data[: start + RECORD.size - 8] + bytes(8) + EMPTY,
            data[:start] + bytes(8) + data[start + 8 :],
        ):
            stream = MappedTimingReader(io.BytesIO(bad), io.StringIO(), self.session)
            with self.assertRaises(ValueError):
                stream.readline()

    def test_missing_tail_is_detected_after_valid_record(self):
        with mapped_writer(self.path, self.session) as save:
            save(4, 0.2, True, 30, 40, 9)
        data = self.path.read_bytes()[: HEADER.size + RECORD.size]
        stream = MappedTimingReader(io.BytesIO(data), io.StringIO(), self.session)
        self.assertEqual(json.loads(stream.readline())["frame"], 4)
        with self.assertRaisesRegex(ValueError, "Truncated"):
            stream.readline()
