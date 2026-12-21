"""Replay a card game using the organizer SDK and record each within-packet first-face decision."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys
import tarfile
from tempfile import TemporaryDirectory

from audit import HERE, assemble, base_for


def replay(name, role, sdk, module):
    sys.path[:0] = [str(module), str(sdk)]
    from card_pairs import CardPairs, face_difference

    events, choices = [], []
    partner = CardPairs.partner

    def observe_choice(self, cell, available, *, explore=False):
        picked = partner(self, cell, available, explore=explore)
        if explore:
            distances = {
                str(j): round(face_difference(self.memory[cell], self.memory[j]), 3)
                for j in available
                if cell in self.memory and j in self.memory
            }
            choices.append(
                dict(
                    seconds=self.last_observation,
                    cell=cell,
                    partner=picked,
                    remembered_distances=distances,
                )
            )
        return picked

    CardPairs.partner = observe_choice
    if role == "trial":
        original = CardPairs.settled_first_face

        def observe(self, obs, cell, current, decode):
            settled = original(self, obs, cell, current, decode)
            if settled:
                events.append(
                    dict(
                        frame=obs.frame,
                        clicked_s=self.acted,
                        cell=cell,
                        box=self.layout[cell],
                        photographs=[
                            {"time": time, "jpeg": sha256(jpeg).hexdigest()}
                            for time, jpeg in obs.frames[-2:]
                        ],
                    )
                )
            return settled

        CardPairs.settled_first_face = observe
    worker = runpy.run_path(
        str(HERE.parents[1] / "animated-number-merge/benchmark.py")
    )["worker"]
    with TemporaryDirectory() as temp:
        work = Path(temp)
        archive = work / "game.tar"
        assemble(HERE / name, base_for(name), archive)
        with tarfile.open(archive) as bundle:
            bundle.extractall(work, filter="data")
        result = worker(work, sdk, module, None, True)
    return dict(
        game=name,
        notebook_role=role,
        **result,
        within_packet_events=events,
        second_choices=choices,
    )


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("game", choices=("parent-a", "parent-b", "trial-a", "trial-b"))
    cli.add_argument("role", choices=("parent", "trial"))
    cli.add_argument("sdk", type=Path)
    cli.add_argument("module", type=Path)
    args = cli.parse_args()
    print(
        json.dumps(
            replay(args.game, args.role, args.sdk.resolve(), args.module.resolve()),
            indent=2,
        )
    )
