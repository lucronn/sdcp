"""Replay one recorded notebook through the public SDK's observation and action types."""

import json
from hashlib import sha256
from pathlib import Path
import sys
import tarfile
from tempfile import TemporaryDirectory

from build_trial import materialize
from records import HERE, Records


def replay(sdk, book, role, *, notebook_sha=None):
    ids = json.loads((HERE / "identity.json").read_bytes())
    assert sha256(book.read_bytes()).hexdigest() == (
        ids[role] if notebook_sha is None else notebook_sha
    )
    result = {}
    with (
        TemporaryDirectory() as work,
        tarfile.open(HERE / "observations.tar.xz") as archive,
    ):
        materialize(book, Path(work))
        sys.path[:0] = [work, str(sdk.resolve())]
        from agent import Agent
        from browser_trial import CONTROLS, GOAL
        from gga.protocol import Action, Observation
        from play import BOARDS

        tape = Records(archive)
        for _, width, seed, fault in BOARDS:
            for mode in ("clean", fault):
                key = f"{seed}-{role}-{mode}"
                participant = Agent()
                info = dict(
                    controls=CONTROLS,
                    description=GOAL,
                    width=width,
                    height=700,
                    fps=20,
                    grid_frames=4,
                )
                actions = []
                for row in tape.rows(key):
                    obs = Observation(
                        tape.jpeg(row["image"]),
                        row["seconds"],
                        info,
                        held={},
                        last_action=row["prior"],
                        frame=row["frame"],
                    )
                    action = participant.step(obs, [])
                    assert isinstance(action, Action) and (
                        action.tool,
                        action.params,
                    ) == (row["tool"], row["params"]), (key, row["frame"], action)
                    actions.append(
                        [row["frame"], row["image"], action.tool, action.params]
                    )
                raw = json.dumps(
                    actions, sort_keys=True, separators=(",", ":")
                ).encode()
                result[key] = dict(turns=len(actions), digest=sha256(raw).hexdigest())
    return result


if __name__ == "__main__":
    print(
        json.dumps(replay(Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3]), indent=2)
    )
