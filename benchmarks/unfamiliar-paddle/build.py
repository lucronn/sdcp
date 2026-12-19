"""Build the anonymous paddle trial from the selected contest notebook bytes."""

from hashlib import sha256
import argparse
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent


def build(parent, target, module=HERE / "paddle.py"):
    raw = parent.read_bytes()
    expected = json.loads((HERE / "protocol.json").read_bytes())["parent"]
    assert sha256(raw).hexdigest() == expected
    notebook = json.loads(raw)
    [agent] = [c for c in notebook["cells"] if c["id"] == "agent"]
    source = "".join(agent["source"])
    old = "        self.flood = FloodPuzzle() if flood_rule(controls, goal) else None"
    configure = """        from paddle import PaddlePlayer, paddle_controls
        binding = paddle_controls(controls, goal)
        self.paddle = PaddlePlayer(binding) if binding else None
"""
    guard = "        if not self.opening and not self.keys and not self.puzzle"
    decide = """        if self.paddle:
            if self.opening:
                opening = self.enter(obs, game_thumbnail(obs.image, 256), now)
                if opening is not None:
                    return opening
            return self.paddle.decide(obs, game_thumbnail, component_boxes)
"""
    assert source.count(old) == source.count(guard) == 1
    source = source.replace(old, configure + old).replace(guard, decide + guard)
    agent["source"] = source.splitlines(keepends=True)
    [template] = [c for c in notebook["cells"] if c["id"] == "flood-puzzle"]
    text = module.read_bytes()
    compile(text, "paddle.py", "exec")
    cell = dict(
        template,
        id="paddle",
        source=("%%writefile paddle.py\n" + text.decode()).splitlines(keepends=True),
    )
    notebook["cells"].insert(notebook["cells"].index(template) + 1, cell)
    output = (json.dumps(notebook, indent=1) + "\n").encode()
    with target.open("xb") as f:
        f.write(output)
    return dict(
        parent=expected,
        candidate=sha256(output).hexdigest(),
        agent=sha256(source.split("\n", 1)[1].encode()).hexdigest(),
        module=sha256(text).hexdigest(),
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("parent", type=Path)
    parser.add_argument("target", type=Path)
    parser.add_argument("--module", type=Path, default=HERE / "paddle.py")
    args = parser.parse_args()
    print(json.dumps(build(args.parent, args.target, args.module), indent=2))
