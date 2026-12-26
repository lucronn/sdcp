"""Replay the first three original Ubuntu requests through a separately installed notebook."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent


def opening(recording, kit, package, control):
    sys.path[:0] = [str(kit), str(package / "installed"), str(HERE.parents[3] / "unfamiliar-paddle")]
    from camera_replay import camera_turns, participant
    from kaggle_evaluation.gga_gateway import _parse_action
    actions = []
    with TemporaryDirectory() as work, participant(package / "installed", kit, package / "sdcp-contest.ipynb",
                                                    Path(work) / "notebook") as (client, identity):
        for t, ctx, obs, _, req in camera_turns(recording, 149, client.serialize_request):
            reply = client.send("predict", req)
            assert not (reply.get("meta") or {}).get("error")
            tool, params = _parse_action(reply)
            actions.append({"frame":t["frame"],"jpeg":sha256(obs["image"]).hexdigest(),
                            "request":ctx["wire_sha256"],"tool":tool,"params":params})
            if len(actions) == 3:
                break
    assert len({a["jpeg"] for a in actions})==1 and [a["frame"] for a in actions]==[4,8,12]
    assert [a["tool"] for a in actions[:2]]==["skip","skip"]
    expected = ("skip", {}) if control else ("press_key", {"key":"r"})
    assert (actions[-1]["tool"],actions[-1]["params"])==expected
    return {"notebook":identity,"actions":actions}


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    for name in ("recording","kit","package"):
        cli.add_argument(name,type=Path)
    cli.add_argument("--control",action="store_true")
    print(json.dumps(opening(**vars(cli.parse_args())),indent=2))
