"""Hold one computed reply for 240 ms without changing the organizer or player decisions."""

from hashlib import sha256
import json
from pathlib import Path
import sys

from common import CASES, OPTICS, PAIRED, RUN, games, read

PAUSE = """
from kaggle_evaluation.gga import gga_inference_server as diagnostic_server
from time import sleep

def delay_one_reply(step):
    delayed = False
    def wrapped(obs, tools):
        nonlocal delayed
        action = step(obs, tools)
        if not delayed and obs.frame >= 12:
            delayed = True
            print(f"[practice diagnostic] holding frame {obs.frame} reply for 240 ms", flush=True)
            sleep(.240)
        return action
    return wrapped

diagnostic_server._agent.step = delay_one_reply(diagnostic_server._agent.step)
"""


def compare(work, kit, package, offline):
    trial = work / "diagnostic"
    trial.mkdir(parents=True)
    source = package / ("installed" if (package / "installed").is_dir() else "source")
    (trial / "source").symlink_to(source, target_is_directory=True)
    raw = (package / "sdcp-contest.ipynb").read_bytes()
    pin = read(PAIRED / "candidate.json")
    assert sha256(raw).hexdigest() == pin["notebook"]
    book = json.loads(raw)
    (server,) = [c for c in book["cells"] if c["id"] == "server"]
    code = "".join(server["source"])
    marker = "server = GGAInferenceServer()\n"
    assert code.count(marker) == 1
    server["source"] = code.replace(marker, marker + PAUSE + "\n").splitlines(True)
    path = trial / "sdcp-contest.ipynb"
    path.write_text(json.dumps(book, indent=1) + "\n")
    pins = {
        "previous": pin,
        "trial": pin | {"notebook": sha256(path.read_bytes()).hexdigest()},
    }
    (work / "builds.json").write_text(json.dumps(pins, indent=2) + "\n")
    games.run(
        work / "games",
        kit,
        package,
        trial,
        offline,
        only="serif",
        fixtures=CASES,
        builds=pins,
        prepare_board=RUN["contest_check"].typography,
    )
    games.score(
        work / "games",
        work / "games.json",
        only="serif",
        fixtures=CASES,
        builds=pins,
        headings=read(OPTICS / "headings.json"),
        kit=kit,
    )
    print(
        RUN["contest_check"].pack(
            work / "games", work / "delay-games.tar.gz", ["serif"]
        )
    )


if __name__ == "__main__":
    compare(*(Path(p).resolve() for p in sys.argv[1:]))
