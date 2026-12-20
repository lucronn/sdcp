"""Run one registered July circuit through the frozen parent's ordinary organizer."""
from pathlib import Path
from runpy import run_path
import sys

from build import build


def play(horizon, project, study, runner, collector, packer):
    label = {2: "two", 3: "three"}[horizon]
    parent = project / "runs/maze-bank-stairs-20261220/nearby-flower/exact-reader/built"
    target = study / label / "linux"
    target.mkdir(parents=True, exist_ok=False)
    book = target / "candidate.ipynb"
    ids = build(parent / "candidate.ipynb", book, horizon)
    expected = {2: "cec6567da3bb12ab7e2bc3113ac48a00bb1bf5a7d78cf19af5b86eb02c5e6210",
                3: "b76bfebddafea722216fa3936144957c9f6bf9de61d46a486ce57e973400850a"}[horizon]
    assert ids["candidate"] == expected
    run_path(str(runner))["run_job"](
        parent / "candidate-project", project / "official", target, "linux", "ordinary",
        "candidate", {"candidate": book}, expected_notebook=expected,
    )
    run_path(str(collector))["collect"](target, target / "records", packer, ["ordinary"])


if __name__ == "__main__":
    play(int(sys.argv[1]), *(Path(arg).resolve() for arg in sys.argv[2:]))
