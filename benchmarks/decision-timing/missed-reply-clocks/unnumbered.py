"""Give a real SDK participant an allowed unnumbered observation from the board archive."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from types import SimpleNamespace


def check(project, kit, game):
    sys.path[:0] = [str(project), str(kit)]
    from agent import Agent
    from gga.protocol import Observation, tools
    from practice_gap_clocks import latest_writer
    from practice_notebook import Observations, game_receipt
    from practice_timing import new_clock, time_agent_calls

    first = json.loads((game / "pictures.json").read_bytes())[0]
    jpeg = (game / "pictures" / (first["image"] + ".jpg")).read_bytes()
    assert sha256(jpeg).hexdigest() == first["image"]
    info = first["info"]
    obs = Observation(image=jpeg, elapsed_s=first["seconds"], info=info, last_action={},
                      held=first["held"], frame=None)
    catalog = tools(info["width"], info["height"])
    expected = Agent().step(obs, catalog)
    assert expected.tool == "click"
    with TemporaryDirectory() as temp:
        folder = Path(temp)
        server = SimpleNamespace(_load_agent=Agent)
        with time_agent_calls(server, folder / "slot", session=new_clock()["session"], writer=latest_writer):
            actual = server._load_agent().step(obs, catalog)
        assert (actual.tool, actual.params) == (expected.tool, expected.params)
        (folder / "opening").mkdir()
        witness = Observations("columns", folder)
        witness.gap_clocks_enabled = True
        witness.receive(dict(frame=None, elapsed_s=obs.elapsed_s, image=jpeg, last_action={}),
                        dict(tool=actual.tool, params=actual.params), 1.0)
        witness.finish()
        native = dict(score=None, action_errors=0, dropped=0, seed=0, render_stats={})
        record = game_receipt("columns", .5, native, {"game_id": "columns", "score": 0}, witness, "fixture", "fixture")
        assert record["decision_grid"] is None
        assert record["missed_reply_clocks"]["coverage"] == "Frame cadence unavailable"
        assert not list((folder / "opening").iterdir())
    return dict(camera=first["image"], frame=None, action=actual.tool, params=actual.params,
                same_as_unwrapped=True, coverage=record["missed_reply_clocks"]["coverage"])


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    for name in ("project", "kit", "game"):
        parser.add_argument(name, type=lambda value: Path(value).resolve())
    args = parser.parse_args()
    print(json.dumps(check(args.project, args.kit, args.game), indent=2))
