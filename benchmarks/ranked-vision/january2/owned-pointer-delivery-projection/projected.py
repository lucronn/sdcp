"""Package the save 15 pointer reviewer with one additional grid step of lead."""

import os
import subprocess
import sys
from unittest.mock import patch

from live import HERE, OUT, PARENT, PARENT_SHA, digest, jam, package, read
from experiments.kaggle_ranked_vision.owned_policy.puzzle_ensemble.build import inherited_files, seal_participant


STUDY = OUT / "pointing-transfer"
TARGET = STUDY / "projected-participant"
MODULE = "sdcp_owned_v3_agent.py"
TAIL = b"""


class Agent(Agent):
    def accept_review(self, obs, tools, proposal):
        selected, disposition = super().accept_review(obs, tools, proposal)
        proof = (selected.meta or {}).get("pointer_review")
        grid = obs.info["grid_frames"]
        if (disposition != "accepted" or not proof or not proof["tracked"]
                or not proof["motion_requested"] or self.frame != proof["source_frame"] + grid):
            return selected, disposition

        # The asynchronous review's original projection reaches this picture.
        # Keep its current-camera check, then lead the next delivery by one grid.
        width, height = self.context[-2:]
        center = [round(value * size) for value, size in zip(proof["pictured_center"], (width, height), strict=True)]
        point = [selected.params["x"], selected.params["y"]]
        target = [now + (now - then) for now, then in zip(point, center, strict=True)]
        if target == point or not (0 <= target[0] < width and 0 <= target[1] < height):
            return selected, disposition
        projected = dict(issuance_frame=self.frame, delivery_frame=self.frame + grid,
                         source_center=center, checked_point=point, target=target)
        meta = selected.meta | {"pointer_review": proof | {"delivery_projection": projected}}
        return base.Action("click", dict(x=target[0], y=target[1]), meta), disposition
"""


def build():
    plan = read(STUDY / "stock-registration.json")
    parent = plan["players"]["parent"]
    hosted = read(PARENT / "hosted/verified.json")
    if (parent["sha256"], hosted["uploaded_notebook_sha256"], hosted["version"]) != (PARENT_SHA, PARENT_SHA, 15):
        raise ValueError("The projection must start with the numbered save 15 player")
    environment = dict(SDCP_OWNED_WEIGHTS_ROOT=parent["weight_mount"], OPENBLAS_NUM_THREADS="1", OMP_NUM_THREADS="1")
    with patch.dict(os.environ, environment):
        original, inherited = inherited_files(PARENT)
        if original[0]["installed"] != parent["installed"]:
            raise ValueError("The parent source differs from the original transfer")
        changed = inherited[MODULE] + TAIL
        installed = parent["installed"] | {MODULE: package.digest(changed)}
        proof = dict(parent=PARENT_SHA, source=package.digest(TAIL), attached_module=MODULE)
        if (TARGET / "build.json").exists():
            built = read(TARGET / "build.json")
        else:
            built = seal_participant(TARGET, original, inherited | {MODULE: changed}, {"pointer_delivery_projection": proof},
                                     compact_transport=True, share_checksums=True, pack_diagnostics=True)
        if built["installed"] != installed or built["pointer_delivery_projection"] != proof:
            raise ValueError("Only the pointer delivery projection may change")
        diagnostic = TARGET / package.CHECK_NAME
        if not diagnostic.exists():
            subprocess.run(["rtk", "proxy", sys.executable, "-Bu", HERE.parent / "package.py", "preflight",
                            "--output", TARGET, "--workdir", TARGET / "preflight-work", "--sdk", jam.KIT], check=True)
        check = read(diagnostic)
        package.validate_check(built, check)
        package.validate_submission(TARGET / package.SUBMISSION)
    notebook = jam.bind(TARGET / "private" / built["code_file"], built["gpu_notebook"])
    enrolled = dict(path=str(notebook), sha256=built["gpu_notebook"], installed=installed,
                    weight_mount=parent["weight_mount"], preflight_sha256=digest(diagnostic))
    receipt = TARGET / "projected-player.json"
    jam.seal(receipt, enrolled)
    print(receipt, built["gpu_notebook"], flush=True)
    return receipt


if __name__ == "__main__":
    build()
