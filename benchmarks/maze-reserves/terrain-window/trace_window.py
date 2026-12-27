"""Record the full-resolution requests separately from the timed player."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import sys
from unittest.mock import patch

from build_trial import HERE

sys.path.insert(0, str(HERE.parent / "visible-charge/last-point/reduced-camera"))
from replay import play


def record(source, kit, camera, notebook, output):
    sys.path[:0] = [str(source), str(kit)]
    import agent

    step = agent.Agent.step
    crop = agent.NativeMazePatch.crop
    requests = []
    frame = None

    def remember_frame(player, observation, tools):
        nonlocal frame
        frame = observation.frame
        return step(player, observation, tools)

    def observe_crop(picture, box):
        image = crop(picture, box)
        assert image.mode == "RGB" and image.size == (box[2] - box[0], box[3] - box[1])
        requests.append(dict(frame=frame, source=sha256(picture.jpeg).hexdigest(), box=box,
                             rgb=sha256(image.tobytes()).hexdigest(), full=picture.board is not None))
        return image

    with patch.object(agent.Agent, "step", remember_frame), patch.object(agent.NativeMazePatch, "crop", observe_crop):
        play(source, kit, camera, notebook, output)
    (output / "windows.json").write_text(json.dumps(requests, indent=2) + "\n")


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("source", "kit", "camera", "notebook", "output"):
        cli.add_argument(name, type=Path)
    record(**vars(cli.parse_args()))
