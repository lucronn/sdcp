"""Exercise the queued-action and movement checks using the three registered native observations."""

from argparse import ArgumentParser
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
import sys

from experiment import HERE, read
from outcomes import previous
from score import parsed


def check(root, kit):
    sys.path[:0] = [str(root / "pins/camera-target/player"), str(kit)]
    import agent
    from gga.protocol import Action
    from hashlib import sha256

    assert (
        sha256(Path(agent.__file__).read_bytes()).hexdigest()
        == read(HERE / "builds.json")["camera-target"]["agent"]
    )
    for name, frame in (
        ("left-first", 48),
        ("left-fifth", 1264),
        ("selected-clean", 1588),
    ):
        race = previous(root, name)
        packets = {p["frame"]: p for p in parsed(race, "packets.jsonl")}

        def raw(at, race=race, packets=packets):
            digest = packets[at]["image"]
            data = (race / "pictures" / (digest + ".jpg")).read_bytes()
            assert sha256(data).hexdigest() == digest
            return data

        row = next(t for t in parsed(race, "turns.jsonl") if t["frame"] == frame)
        action = Action(row["tool"], row["params"])
        obs = SimpleNamespace(
            frame=frame,
            info={"grid_frames": 4},
            program=packets[frame]["program"],
            image=raw(frame),
            last_action=packets[frame]["last_action"],
        )

        def marks(at):
            return agent.road_marks(
                agent.race_colors(agent.track_image(raw(at))).hazards
            )

        old = marks(frame - 4)
        scroll = SimpleNamespace(squares=marks(frame))
        queue = [agent.accepted(obs.program, k) for k in range(frame, frame + 4)]
        pending = None if name == "selected-clean" else (frame, queue)
        expected = (
            [[], ["ArrowLeft"], ["ArrowLeft"], []]
            if pending is None
            else [["ArrowUp"]] * 4
        )
        for portable in (False, True):
            with patch.object(agent, "np", None if portable else agent.np):
                result = agent.escape_reply(obs, scroll, old, action, pending)
                assert agent.escape_reply_keys(result, 4) == expected
        assert agent.escape_reply(obs, scroll, [], action, pending) is None
        if pending is not None:
            for stale in (None, (frame - 4, queue), (frame, [[]] * 4)):
                assert agent.escape_reply(obs, scroll, old, action, stale) is None
            obs.last_action = {"ok": False}
            assert agent.escape_reply(obs, scroll, old, action, pending) is None
    print(
        "Three real decision pictures matched on both mask readers. Missing motion and stale or rejected queues kept the ordinary reply."
    )


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("root", type=Path)
    p.add_argument("kit", type=Path)
    args = p.parse_args()
    check(args.root.resolve(), args.kit.resolve())
