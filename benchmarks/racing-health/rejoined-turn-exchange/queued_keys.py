"""Check whether changing only the queued steering explains the next reply on an unchanged camera."""

from functools import lru_cache
from hashlib import sha256
from types import SimpleNamespace

from race_packets import CATALOG, restore
from assess import parsed


def next_reply(agent, original, exchanged, frame):
    folders = (original, exchanged)
    streams = [parsed(folder, "packets.jsonl") for folder in folders]
    replies = [
        {
            row["frame"]: [row["tool"], row["params"]]
            for row in parsed(folder, "turns.jsonl")
        }
        for folder in folders
    ]
    if any(
        [r["frame"] for r in stream if r["frame"] <= frame]
        != list(range(4, frame + 1, 4))
        for stream in streams
    ):
        return {"complete_prefix": False}
    targets = [next(p for p in stream if p["frame"] == frame) for stream in streams]
    assert all(
        targets[0][k] == targets[1][k] for k in ("frame", "image", "frames", "history")
    )
    assert targets[0]["program"] != targets[1]["program"]

    def as_reply(action):
        return [action.tool, action.params]

    def replay(i):
        folder = folders[i]
        catalog = None
        ordinary, exchanged_only = agent.Agent(), agent.Agent()

        @lru_cache(maxsize=16)
        def jpeg(key):
            data = (folder / "pictures" / (key + ".jpg")).read_bytes()
            assert sha256(data).hexdigest() == key
            return data

        for packet in streams[i]:
            catalog = packet.get(CATALOG, catalog)
            fields = restore(packet, catalog, jpeg)
            actual = as_reply(ordinary.step(SimpleNamespace(**fields), catalog))
            if packet["frame"] == frame:
                assert actual == replies[i][frame]
                changed = as_reply(
                    exchanged_only.step(
                        SimpleNamespace(
                            **(fields | {"program": targets[1 - i]["program"]})
                        ),
                        catalog,
                    )
                )
                return dict(
                    native=actual,
                    program_only=changed,
                    matches_other_native=changed == replies[1 - i][frame],
                )
            assert (
                as_reply(exchanged_only.step(SimpleNamespace(**fields), catalog))
                == actual
            )
            if packet["frame"] != frame - 4 or i == 0:
                assert actual == replies[i][packet["frame"]]
        raise ValueError("Missing next decision")

    return dict(
        complete_prefix=True,
        frame=frame,
        picture=targets[0]["image"],
        camera_frames=targets[0]["frames"],
        history=targets[0]["history"],
        programs=[p["program"] for p in targets],
        original=replay(0),
        exchanged=replay(1),
    )
