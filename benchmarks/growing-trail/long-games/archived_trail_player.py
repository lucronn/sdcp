"""Load the frozen trail player and reconstruct its organizer observations from one archive."""

from hashlib import sha256
import json
import sys

from audit import contents


def archived_player(runtime, kit, source, ids):
    for module, field in (("growing_trail.py", "module"), ("agent.py", "agent")):
        assert sha256((runtime / module).read_bytes()).hexdigest() == ids[field]
    sys.path[:0] = [str(runtime), str(kit)]
    from agent import Agent
    import growing_trail

    files = contents(source)
    served = json.loads(files["served.json"])
    assert (
        served["notebook"] == ids["candidate"]
        and served["growing_trail"] == ids["module"]
        and served["agent"] == ids["agent"]
    )
    catalog, records = gateway_observations(files)
    return Agent(), growing_trail, catalog, records, served


def gateway_observations(files):
    from gga.protocol import Observation, tools

    records = json.loads(files["pictures.json"])
    replies = list(map(json.loads, files["turns.jsonl"].splitlines()))
    duration = json.loads(files["practice.json"])["game_s"]
    info = records[0]["info"]
    catalog = tools(info["width"], info["height"])

    def observations():
        for packet, row in zip(records, replies, strict=True):
            assert packet["frame"] == row["frame"]
            assert packet["image"] == row["image_sha256"] == packet["recent"][-1][1]
            frames = [(t, files["pictures/" + k + ".jpg"]) for t, k in packet["recent"]]
            yield (
                Observation(
                    image=frames[-1][1],
                    elapsed_s=packet["seconds"],
                    frame=packet["frame"],
                    info=dict(info, remaining_s=round(duration - packet["seconds"], 5)),
                    frames=frames,
                    held=packet["held"],
                    last_action=row["previous"],
                ),
                row,
            )

    return catalog, observations()
