"""Trace named image operations in a fresh notebook responding to a recorded official request."""

from functools import wraps
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import time


def serve(project, official, notebook):
    sys.path[:0] = [str(official), str(project)]
    from kaggle_evaluation.gga import gga_inference_server as server
    from PIL import Image
    from practice_notebook import serve_notebook

    load_agent = server._load_agent
    events = []
    phase = "notebook setup"

    def observe(module, name, label):
        original = getattr(module, name)

        @wraps(original)
        def measured(*args, **kwargs):
            before = Image._initialized if label == "standard readers" else None
            new = set(Image.OPEN) if before is not None else set()
            tick = time.thread_time_ns()
            try:
                return original(*args, **kwargs)
            finally:
                cpu = time.thread_time_ns() - tick
                event = {"phase": phase, "function": label, "thread_cpu_ns": cpu}
                if before is not None:
                    event.update(
                        before=before,
                        after=Image._initialized,
                        added_formats=sorted(set(Image.OPEN) - new),
                    )
                events.append(event)

        setattr(module, name, measured)

    observe(Image, "preinit", "standard readers")

    def load(*args, **kwargs):
        nonlocal phase
        phase = "construct"
        player = load_agent(*args, **kwargs)
        game = sys.modules[player.__class__.__module__]
        # The standard builder imported jpeg_rows while compiling its native library.
        native = sys.modules.get("jpeg_rows")
        if native is not None:
            observe(native, "_decoder", "native JPEG library lookup")
            observe(native, "read_half_contrast", "native road crop")
        observe(Image, "open", "open image")
        observe(game, "track_image", "read road")
        observe(game, "race_colors", "measure colors")
        if hasattr(game, "race_title_present"):
            observe(game, "race_title_present", "read blue title strip")
        step = player.step

        def timed(obs, tools):
            nonlocal phase
            phase = "first decision"
            tick = time.thread_time_ns()
            action = step(obs, tools)
            cpu = time.thread_time_ns() - tick
            record = {
                "image": sha256(obs.image).hexdigest(),
                "frame": obs.frame,
                "action": [action.tool, action.params],
                "step_thread_cpu_ns": cpu,
                "events": events,
            }
            Path("profile.json").write_text(json.dumps(record, indent=2) + "\n")
            return action

        player.step = timed
        phase = "ready"
        return player

    server._load_agent = load
    serve_notebook(notebook)


def replay(project, official, notebook, message, directory):
    sys.path[:0] = [str(official), str(project)]
    from kaggle_evaluation.core import relay, serialization
    proto = serialization.kaggle_evaluation_proto
    from practice_notebook import wait_for_server

    raw = message.read_bytes()
    original = proto.KaggleEvaluationRequest.FromString(raw)
    assert (
        original.name == "predict" and len(original.args) == 1 and not original.kwargs
    )
    argument = serialization.deserialize(original.args[0])
    obs = argument["observation"]
    assert obs["frame"] == 4
    directory.mkdir(parents=True)
    command = [
        sys.executable,
        str(Path(__file__).resolve()),
        "serve",
        str(project),
        str(official),
        str(notebook),
    ]
    with (directory / "server.log").open("x") as log:
        env = dict(os.environ, GGA_ROOT=str(official), KAGGLE_IS_COMPETITION_RERUN="1")
        process = subprocess.Popen(
            command, cwd=directory, env=env, stdout=log, stderr=subprocess.STDOUT
        )
        try:
            port, identity = wait_for_server(process, directory)
            assert identity == sha256(notebook.read_bytes()).hexdigest()
            client = relay.Client("127.0.0.1", port=port)
            assert client.send("predict", {"ping": True}) == {"ready": True}
            result = client.send("predict", argument)
            assert result == {
                "tool": "press_key",
                "params": {"key": "Space"},
                "meta": {},
            }
            profile = json.loads((directory / "profile.json").read_bytes())
            assert (
                profile["image"] == sha256(obs["image"]).hexdigest()
                and profile["frame"] == 4
            )
            profile.update(notebook=identity, wire_sha256=sha256(raw).hexdigest())
            return profile
        finally:
            process.terminate()
            try:
                process.wait(timeout=10)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait()


if __name__ == "__main__":
    command = sys.argv[1]
    paths = [Path(x).resolve() for x in sys.argv[2:]]
    if command == "serve":
        serve(*paths)
    elif command == "replay":
        print(json.dumps(replay(*paths), indent=2))
    else:
        raise ValueError(command)
