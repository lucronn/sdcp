"""Replay the first opportunity from the archived board through both real controllers."""

import json
import sys
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent
COST = HERE.parent / "rotation/placement-cost"
sys.path.insert(0, str(COST))
from replay import KEYS, load_module, patch, players

sys.path.insert(0, str(HERE.parent))
from check_games import contents

DOWN = ("press_key", {"key": "ArrowDown"})
DOUBLE = (
    "sequence",
    {
        "steps": [
            {"keys": ["ArrowDown"], "duration_frames": 1},
            {"keys": [], "duration_frames": 1},
            {"keys": ["ArrowDown"], "duration_frames": 1},
            {"keys": [], "duration_frames": 0},
        ]
    },
)


def replay_fork(name):
    initial = name == "initial"
    version = HERE if name == "release_first" else HERE / name
    ids = json.loads((version / "identity.json").read_bytes())
    files = contents(COST / "live-previous.tar.xz")
    frames = json.loads(files["pictures.json"])
    turns = list(map(json.loads, files["turns.jsonl"].splitlines()))
    controls = frames[0]["info"]
    with players() as modules, TemporaryDirectory() as tmp:
        folder = Path(tmp)
        module_file = folder / "falling_blocks.py"
        module_file.write_bytes((HERE.parent / module_file.name).read_bytes())
        patch(folder, HERE.parent / "rotation/rotation.patch")
        assert sha256(module_file.read_bytes()).hexdigest() == ids["previous_module"]
        patch(folder, version / "double-descent.patch")
        assert sha256(module_file.read_bytes()).hexdigest() == ids["candidate_module"]
        candidate = load_module("double_descent", module_file)
        original = modules["previous"].BlockPlayer(KEYS)
        trial = candidate.BlockPlayer(KEYS)
        held_down_confirmations = 0
        for index, (frame, turn) in enumerate(
            zip(frames[:200], turns[:200], strict=True)
        ):
            assert (
                turn["frame"] == frame["frame"]
                and turn["image_sha256"] == frame["image"]
            )
            image = files["pictures/" + frame["image"] + ".jpg"]
            assert sha256(image).hexdigest() == frame["image"]
            obs = SimpleNamespace(
                frame=frame["frame"],
                elapsed_s=frame["seconds"],
                image=image,
                info=dict(controls),
                last_action=turn["previous"],
                held=frame["held"],
            )
            parent = original.decide(obs)
            assert parent == (turn["tool"], turn["params"])
            prior = deepcopy(trial)
            action = trial.decide(obs)
            if (
                action == parent
                and prior.last_down
                and frame["held"].get("keys") == ["ArrowDown"]
                and parent == DOWN
            ):
                held_down_confirmations += 1
            if action == parent:
                if name == "confirmed" and turn["frame"] == 60:
                    at_application = prior
                    application_obs = deepcopy(obs)
                continue
            double_after_release = (
                "sequence",
                {"steps": [{"keys": [], "duration_frames": 1}] + DOUBLE[1]["steps"]},
            )
            assert (
                not initial
                and parent == DOWN
                and action == double_after_release
                and trial.last_down is None
            )
            if name == "confirmed":
                # At 60 the earlier move was only just applied. Frame 64 is
                # the first decision picture which can show its effect.
                assert obs.frame == 64 and prior.last_down.frame == 60
                assert turns[index - 1]["previous"]["frame"] == prior.last_down.frame
                assert turns[index - 2]["params"] == {"key": "ArrowDown"}
                assert frames[index - 1]["image"] != frame["image"]
                for old_receipt in (
                    {},
                    {**application_obs.last_action, "dropped": True},
                ):
                    replayed = deepcopy(at_application)
                    altered = deepcopy(application_obs)
                    altered.last_action = old_receipt
                    assert replayed.decide(altered) == DOWN
                    assert replayed.decide(obs) == DOWN
                reset = deepcopy(obs)
                reset.elapsed_s = 0
                assert deepcopy(prior).decide(reset)[0] != "sequence"
            break
        else:
            if initial:
                assert held_down_confirmations > 0
                return dict(
                    archived_decisions=index + 1,
                    same_actions=index + 1,
                    two_tap_sequences=0,
                    repeat_down_with_down_still_held=held_down_confirmations,
                )
            raise AssertionError("No two-tap action in the archived opening")

        def ordinary(**changes):
            altered = deepcopy(obs)
            for k, v in changes.items():
                setattr(altered, k, v)
            assert deepcopy(prior).decide(altered) == DOWN

        checks = []
        for key, value in (
            ("ok", False),
            ("replaced", True),
            ("dropped", True),
            ("error", "refused"),
            ("notice", "paused"),
            ("tool", "sequence"),
            ("run_frame", prior.last_down.frame),
            ("received_frame", obs.frame + 1),
            ("frame", obs.frame - 4),
        ):
            ordinary(last_action={**obs.last_action, key: value})
            checks.append(key)
        ordinary(last_action={})
        ordinary(frame=obs.frame + 4)
        ordinary(info={**controls, "grid_frames": 5})
        ordinary(info={**controls, "controls": "Down instantly drops the piece."})
        for held in (
            {},
            {"keys": ["ArrowLeft"], "buttons": []},
            {"keys": [], "buttons": [0]},
        ):
            ordinary(held=held)
        free = deepcopy(obs)
        free.held = {"keys": [], "buttons": []}
        assert deepcopy(prior).decide(free) == DOUBLE
        assert deepcopy(prior).decide(
            SimpleNamespace(**{**vars(obs), "image": b""})
        ) == ("skip", {})
        witness = prior.last_down
        current = trial.previous_cells - trial.pile
        height = len(trial.grid.ys)
        assert witness.ready_for_two(obs, current, trial.pile, height, KEYS[-1])
        assert not witness.ready_for_two(
            obs, witness.piece, trial.pile, height, KEYS[-1]
        )
        assert not witness.ready_for_two(
            obs, {(x + 1, y) for x, y in current}, trial.pile, height, KEYS[-1]
        )
        assert not witness.ready_for_two(
            obs, current, trial.pile, max(y for _, y in current) + 5, KEYS[-1]
        )
        x, y = max(current, key=lambda p: (p[1], p[0]))
        obstruction = frozenset(trial.pile | {(x, y + 5)})
        assert not witness.ready_for_two(obs, current, obstruction, height, KEYS[-1])
        blocked = candidate.SingleDescent(witness.frame, witness.piece, obstruction)
        assert not blocked.ready_for_two(obs, current, obstruction, height, KEYS[-1])
        assert trial.decide(obs) == ("skip", {})
        return dict(
            frame=obs.frame,
            common_choices=index,
            picture=frame["image"],
            previous_frame=witness.frame,
            previous_top=min(y for _, y in witness.piece),
            current_top=min(y for _, y in current),
            depth=height,
            control=controls["controls"],
            negative_receipt_fields=checks,
            previous=parent,
            candidate=action,
        )


def check_builds():
    for host, system in (("mac", "Darwin"), ("linux", "Linux")):
        record = json.loads((HERE / f"{host}-build.json").read_bytes())
        assert record["host"] == system
        for version, folder in (
            ("initial", HERE / "initial"),
            ("release_first", HERE),
            ("confirmed", HERE / "confirmed"),
            ("reacquire", HERE / "reacquire"),
        ):
            identity = json.loads((folder / "identity.json").read_bytes())
            assert record["builds"][version] == {
                "built": identity["candidate"],
                "module": identity["candidate_module"],
                "builder": identity["builder_after"],
            }


if __name__ == "__main__":
    check_builds()
    print(
        json.dumps(
            {k: replay_fork(k) for k in ("initial", "release_first", "confirmed")},
            indent=2,
        )
    )
