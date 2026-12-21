"""Report where the frozen trial actually used the prior picture on a recorded game."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys


def trace(game, sdk, trial, benchmark):
    sys.path[:0] = [str(trial.resolve()),str(sdk.resolve())]
    from card_pairs import CardPairs
    remember = CardPairs.remember_brief_partner
    events = []
    def observed(self, obs, current, stable, decode):
        prior = set(self.memory)
        remember(self,obs,current,stable,decode)
        if self.memory.keys() != prior:
            a,b = self.turn
            assert set(self.memory) - prior == {b} and a in stable
            old,latest = obs.frames[-2:]
            events.append(dict(frame=obs.frame, game_s=obs.elapsed_s, earlier_s=old[0], selected_s=self.acted,
                               earlier_jpeg=sha256(old[1]).hexdigest(), current_jpeg=sha256(latest[1]).hexdigest(),
                               first_box=self.layout[a], second_box=self.layout[b]))
    CardPairs.remember_brief_partner=observed
    try:
        check=runpy.run_path(str(benchmark))["worker"](game,sdk,trial,None,True)
    finally:
        CardPairs.remember_brief_partner=remember
    assert check["first_change"] is None
    return dict(controls_replayed=check["matching_prefix"],events=events)


if __name__ == "__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    for key in ("game","sdk","trial","benchmark"):
        parser.add_argument(key,type=Path)
    print(json.dumps(trace(**vars(parser.parse_args())),indent=2))
