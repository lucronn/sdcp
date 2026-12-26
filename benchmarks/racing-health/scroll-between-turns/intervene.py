"""Restore only the previous scroll reading on the first changed original control camera."""

from argparse import ArgumentParser
from copy import deepcopy
from functools import lru_cache
from hashlib import sha256
import json
from pathlib import Path
import sys
from types import SimpleNamespace
from unittest.mock import patch

from run import HERE, read, save


def exchange(root, case, forecast):
    if not forecast["steering"]:
        return {"frame": None}
    decision = forecast["steering"][0]
    f = decision["frame"]
    changed = next((row for row in forecast["changes"] if row["frame"] == f), None)
    if changed is None:
        return dict(frame=f, picture=decision["picture"], current_rate_changed=False)
    sys.path[:0] = [str(root / "trial"), str(root / "kit"), str(HERE.parent / "visible-cap")]
    from agent import Agent
    from race_packets import CATALOG, restore

    assert (
        sha256((root / "trial/agent.py").read_bytes()).hexdigest()
        == read(HERE / "builds.json")["trial"]["agent"]
    )
    game = root / (case + "-release")

    @lru_cache(maxsize=48)
    def picture(key):
        raw = (game / "pictures" / (key + ".jpg")).read_bytes()
        assert sha256(raw).hexdigest() == key
        return raw

    catalog = None
    driver = Agent()

    def step(player, obs):
        answer = player.step(obs, catalog)
        return [answer.tool, answer.params]

    with (game / "packets.jsonl").open() as stream, (game / "turns.jsonl").open() as turns:
        for packet, row in zip(stream, turns, strict=True):
            p, t = json.loads(packet), json.loads(row)
            catalog = p.get(CATALOG, catalog)
            obs = SimpleNamespace(**restore(p, catalog, picture))
            if obs.frame != f:
                assert step(driver, obs) == [t["tool"], t["params"]]
                continue
            assert p["image"] == decision["picture"] == changed["picture"]
            other = deepcopy(driver)
            actual = step(driver, obs)
            assert actual == decision["trial"] and driver.race_scroll.speed == changed["trial"]
            meter = other.race_scroll
            normal = meter.observe

            def use_prior(*args, **kwargs):
                assert normal(*args, **kwargs) == changed["trial"]
                meter.speed = changed["release"]
                return meter.speed

            with patch.object(meter, "observe", side_effect=use_prior):
                counterfactual = step(other, obs)
            return dict(
                frame=f,
                picture=p["image"],
                current_rate_changed=True,
                release_speed=changed["release"],
                trial_speed=changed["trial"],
                actual_trial=actual,
                actual_control=decision["release"],
                restored=counterfactual,
                restored_control_steering=counterfactual == decision["release"],
            )
    raise ValueError("The changed frame is absent from the first attempt")


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("root", type=Path)
    p.add_argument("case")
    for arg in ("forecast", "output"):
        p.add_argument(arg, type=Path)
    a = p.parse_args()
    save(a.output, exchange(a.root, a.case, read(a.forecast)))
