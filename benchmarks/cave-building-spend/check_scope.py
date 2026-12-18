"""Exercise the candidate's normal HUD cache across real construction and excavation orders."""

import json
import sys
from hashlib import sha256
from pathlib import Path

from fields import HERE, grade, samples


def check(runtime):
    sys.path.insert(0, str(runtime.resolve()))
    import agent

    ids = json.loads((HERE / "scoped/identity.json").read_bytes())
    assert (
        sha256(Path(agent.__file__).read_bytes()).hexdigest() == ids["candidate_agent"]
    )
    rows = grade()
    for row, (_, path, x, _, _, _) in zip(rows, samples(), strict=True):
        view = agent.cave_image(path.read_bytes(), bands=True, resource_first=True)
        hud = agent.cave_ink(view.crop((0, 498, 960, 526)))
        assert agent.cave_number(hud, x) == row["parent"]
        scoped = agent.cave_number(hud, x, build_stone=(x == 749))
        assert scoped == (row["candidate"] if x == 749 else row["parent"])

    selected = HERE.parent / "cave-three-nine/selection"
    names = json.loads((selected / "games/mac-candidate/source.json").read_bytes())[
        "pictures"
    ]
    raw = (selected / "pictures" / names["cave_build_offer-608.jpg"]).read_bytes()
    board = agent.cave_image(raw, bands=True, resource_first=True)
    manager = agent.CaveManager()
    output = []
    for label, expected in (
        (None, 10),
        ("dig", 10),
        ("inspect site", 18),
        ("build", 18),
        ("dig", 10),
        ("build", 18),
        (None, 10),
    ):
        manager.order = agent.CaveOrder(label, (332, 252), 30.0) if label else None
        seen = manager.read_balances(board)
        assert seen == (2, 2, expected) and manager.hud_pixels
        assert manager.read_balances(board) is seen
        output.append([label, *seen])
    manager.reset_battle()
    assert manager.hud_pixels is None and manager.read_balances(board) == (2, 2, 10)
    return {
        "fields": len(rows),
        "source": ids["candidate_agent"],
        "same_picture": sha256(raw).hexdigest(),
        "cache_sequence": output,
        "reset": True,
    }


if __name__ == "__main__":
    print(json.dumps(check(Path(sys.argv[1])), indent=2))
