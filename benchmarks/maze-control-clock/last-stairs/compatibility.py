"""Run the shared release qualification against the two frozen maze contestants."""
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

from trial import BENCH, HERE


def qualify(root):
    sys.path.insert(0, str(BENCH / "pictured-minefield/responsive-grid"))
    from stock import qualify as qualify_stock
    release = json.loads((BENCH / "first-person-maze/opening-bounds/stock-clock/inputs.json").read_bytes())
    builds = json.loads((HERE / "identity.json").read_bytes())
    for role in builds.values():
        role["cells"] = 24
    settings = dict(parent=release["release"], source=release["source"], notebook=release["notebook"],
                    cases={}, schedule={}, test_file="test_deadline.py", test_counts=[695, 701])
    with TemporaryDirectory() as temp:
        study = Path(temp)
        (study / "reader.patch").symlink_to(HERE / "agent.py.patch")
        (study / "test_deadline.py").symlink_to(HERE / "test_deadline.py")
        (study / "practice.json").write_text(json.dumps(settings))
        (study / "builds.json").write_text(json.dumps(builds))
        qualify_stock(root, study)


if __name__ == "__main__":
    qualify(Path(sys.argv[1]).resolve())
