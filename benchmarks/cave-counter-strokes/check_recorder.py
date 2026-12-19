"""Exercise the imports used by both ordinary practice witnesses on an original game picture."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys


def check(project, picture, identity):
    project = project.resolve()
    sys.path.insert(0, str(project))
    import cave_practice
    import cave_excavation
    import cave_practice_digits

    path = Path(cave_practice_digits.__file__).resolve()
    assert path == project / "cave_practice_digits.py"
    assert (
        cave_excavation.cave_number
        is cave_practice.cave_number
        is cave_practice_digits.cave_number
    )
    ids = json.loads(identity.read_bytes())
    digest = sha256(path.read_bytes()).hexdigest()
    assert digest in (ids["practice_reader"], ids["trial_observer"])
    data = picture.read_bytes()
    assert (
        sha256(data).hexdigest()
        == "2701da125c2fa5bba05acd3ca01593cc7ade37248e55cc4846def2597a009d38"
    )
    screen, _, hud = cave_practice.read_scene(data)
    iron = cave_practice.cave_number(hud, 416)
    assert screen == "battle" and iron == (
        26 if digest == ids["trial_observer"] else 25
    )
    return dict(
        observer=digest,
        notebook=sha256(
            (project / "runs/verified-notebooks/current.ipynb").read_bytes()
        ).hexdigest(),
        jpeg=sha256(data).hexdigest(),
        iron=iron,
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("project", type=Path)
    p.add_argument("picture", type=Path)
    p.add_argument(
        "--identity", type=Path, default=Path(__file__).with_name("identity.json")
    )
    args = p.parse_args()
    print(json.dumps(check(args.project, args.picture, args.identity), indent=2))
