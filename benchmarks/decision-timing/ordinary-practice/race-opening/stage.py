"""Prepare an isolated copy of the host's normal practice runner for the trace."""

from hashlib import sha256
from pathlib import Path
import shutil
import sys


def stage(project, dest):
    timing = (project / "practice_timing.py").read_bytes()
    assert (
        sha256(timing).hexdigest()
        == "320d2ab9485c668c878a3ac389108e7ff5ba698e2455aeb48a7104f9decea7d0"
    )
    old = "            agent = load_agent(*args, **kwargs)\n"
    anchor = timing.decode()
    assert anchor.count(old) == 1
    dest.mkdir()
    for source in project.glob("*.py"):
        if source.name == "practice_timing.py":
            continue
        if source.name == "practice_notebook.py":
            shutil.copy2(source, dest / source.name)
        else:
            (dest / source.name).symlink_to(source.resolve())
    (dest / "practice_assets").symlink_to((project / "practice_assets").resolve())
    (dest / "practice_timing.py").write_text(
        anchor.replace(
            old,
            old
            + "            from opening_probe import observed\n"
            + "            agent = observed(agent, session)\n",
        )
    )
    shutil.copy2(Path(__file__).with_name("opening_probe.py"), dest)


if __name__ == "__main__":
    stage(*(Path(arg).resolve() for arg in sys.argv[1:]))
