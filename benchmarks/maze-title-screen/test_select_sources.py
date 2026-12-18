"""A failed registry rename must put both sources back, and an installation can be retried."""

import json
import os
import tempfile
import unittest
from hashlib import sha256
from pathlib import Path
from unittest.mock import patch

from select_title import install_verified


def digest(data):
    return sha256(data).hexdigest()


class CompanionReleaseTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.project = Path(tmp.name)
        self.registry = self.project / "runs/verified-notebooks"
        (self.registry / "by-sha256").mkdir(parents=True)
        self.parent, self.new = b"old agent", b"new agent"
        self.observer = self.project / "cave_practice_digits.py"
        self.observer.write_bytes(b"old observer")
        (self.project / "agent.py").write_bytes(self.parent)
        self.notebook = self.project / "trial.ipynb"
        candidate = json.dumps(
            {
                "cells": [
                    {
                        "id": "agent",
                        "source": ["%%writefile agent.py\n", self.new.decode()],
                    }
                ]
            }
        ).encode()
        self.notebook.write_bytes(candidate)
        by = digest(b"old notebook")
        previous = Path("by-sha256") / (by + ".ipynb")
        (self.registry / previous).write_bytes(b"old notebook")
        self.current = self.registry / "current.ipynb"
        self.current.symlink_to(previous)
        self.ids = {
            "selected": by,
            "selected_agent": digest(self.parent),
            "candidate": digest(candidate),
            "candidate_agent": digest(self.new),
        }
        self.run = self.project / "practice"
        (self.run / "notebook").mkdir(parents=True)
        (self.run / "notebook/agent.py").write_bytes(self.new)
        (self.run / "notebook/listening.json").write_text(
            json.dumps({"notebook_sha256": digest(candidate)})
        )
        eps = [
            {
                "game": k,
                "steps": 149,
                "game_s": 30,
                "wall_capped_s": None,
                "refused": 0,
                "agent_errors": 0,
                "dropped": 0,
                "notebook_sha256": digest(candidate),
                "source_sha256": digest(self.new),
            }
            for k in ("blarglike", "asteroid_capitalist", "off_line", "cavebots")
        ]
        self.evidence = self.run / "practice.json"
        self.evidence.write_text(json.dumps({"episodes": eps}))

    def install(self):
        return install_verified(
            self.project,
            self.notebook,
            self.ids,
            self.evidence,
            self.run,
            "mac",
            False,
            342,
            "test",
            game_seconds=30,
            extra_sources={
                self.observer.name: (
                    digest(b"old observer"),
                    digest(b"new observer"),
                    b"new observer",
                )
            },
        )

    def test_roll_back_and_retry(self):
        rename = os.replace

        def fail_at_link(a, b):
            if b == self.current:
                raise OSError("test link failure")
            return rename(a, b)

        with (
            patch.object(os, "replace", side_effect=fail_at_link),
            self.assertRaises(OSError),
        ):
            self.install()
        self.assertEqual(self.current.read_bytes(), b"old notebook")
        self.assertEqual((self.project / "agent.py").read_bytes(), self.parent)
        self.assertEqual(self.observer.read_bytes(), b"old observer")
        self.assertFalse(
            list((self.registry / "qualifications").rglob("test-mac.json"))
        )
        self.assertEqual(self.install(), self.install())
        self.assertEqual(self.current.read_bytes(), self.notebook.read_bytes())
        self.assertEqual(self.observer.read_bytes(), b"new observer")
        self.assertEqual((self.project / "agent.py").read_bytes(), self.new)

    def test_preserve_concurrent_edit(self):
        self.observer.write_bytes(b"someone else's edit")
        with self.assertRaises(AssertionError):
            self.install()
        self.assertEqual(self.observer.read_bytes(), b"someone else's edit")
        self.assertEqual(self.current.read_bytes(), b"old notebook")

    def test_existing_fifteen_second_guest_install(self):
        episodes = json.loads(self.evidence.read_bytes())["episodes"]
        for episode in episodes:
            episode.update(steps=74, game_s=15)
        self.evidence.write_text(json.dumps({"episodes": episodes}))
        receipt = install_verified(
            self.project,
            self.notebook,
            self.ids,
            self.evidence,
            self.run,
            "linux",
            False,
            282,
            "existing",
        )
        self.assertEqual(receipt["circuit_turns"], 296)
        self.assertNotIn("companion_sources", receipt)
        self.assertEqual((self.project / "agent.py").read_bytes(), self.parent)
        self.assertEqual(self.observer.read_bytes(), b"old observer")


if __name__ == "__main__":
    unittest.main()
