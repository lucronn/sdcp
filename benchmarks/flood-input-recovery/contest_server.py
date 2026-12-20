"""Serve a frozen contestant through the stock organizer relay."""

from contextlib import contextmanager
import hashlib, os, subprocess, sys
from pathlib import Path
from time import perf_counter
from kaggle_evaluation import gga_gateway
from kaggle_evaluation.core import relay
from practice_notebook import wait_for_server


def digest(blob):
    return hashlib.sha256(blob).hexdigest()


@contextmanager
def server(notebook, directory):
    directory.mkdir()
    script = Path(sys.modules["practice_notebook"].__file__).resolve()
    env = dict(
        os.environ,
        KAGGLE_IS_COMPETITION_RERUN="1",
        PYTHONUNBUFFERED="1",
        PYTHONPATH=str(Path(os.environ["GGA_ROOT"])),
    )
    with (directory / "server.log").open("w") as log:
        p = subprocess.Popen(
            [sys.executable, str(script), "--serve", str(notebook.resolve())],
            cwd=directory,
            env=env,
            stdout=log,
            stderr=subprocess.STDOUT,
        )
        try:
            port, code = wait_for_server(p, directory)
            assert digest(notebook.read_bytes()) == code
            gateway = gga_gateway.GGAGateway(
                file_share_dir=str((directory / "shared").resolve())
            )
            gateway.clients[gateway.server_names[0]] = relay.Client(
                "127.0.0.1", ports=[port]
            )
            gateway.set_response_timeout_seconds(gga_gateway.DECISION_LIMIT_S)

            def call(obs):
                request = gateway._observation_request(
                    gga_gateway._serialize_observation(obs), []
                )
                t = perf_counter()
                a = gateway.predict(request)
                assert not (a.get("meta") or {}).get("error"), a
                return a, round(1000 * (perf_counter() - t), 2)

            yield call
        finally:
            p.terminate()
            try:
                p.wait(timeout=8)
            except subprocess.TimeoutExpired:
                p.kill()
                p.wait()
