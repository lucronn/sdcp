"""Build a separate contest notebook from the byte-verified selected release."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import sys


RELEASE = "74f5ff0be189bd87abca610dff5d48040c83b156e17f017cf2ecc44571d29b0f"
HERE = Path(__file__).resolve().parent


def encode(book):
    return (json.dumps(book, indent=1) + "\n").encode()


def insert_after(text, anchor, addition):
    if text.count(anchor) != 1:
        raise ValueError("Unexpected release layout")
    return text.replace(anchor, anchor + addition)


def build(source, output, mode):
    sys.path.insert(0, str(source))
    from build_submission import build_notebook, code_cell
    from notebook_imports import python_cells

    player = (source / "agent.py").read_text()
    original = encode(build_notebook(player))
    if sha256(original).hexdigest() != RELEASE:
        raise ValueError("Rebuilt source differs from the scored release")

    additions = []
    if mode != "control":
        player = insert_after(
            player,
            '    """Read an explicit movement legend. None leaves conventional bindings eligible."""\n',
            '    if "|" in controls:\n'
            '        from movement import table_directions\n'
            '        table = table_directions(controls, tiles=tiles, steering=steering)\n'
            '        if table is not None:\n'
            '            return table\n',
        )
        additions.append("movement")
    if mode == "combined":
        idle = (
            "        if not self.opening and not self.keys and not self.puzzle and not self.runner "
            "and not self.ordered and not self.flood and not self.group_game and not self.toggles:\n"
        )
        original_skip = idle + "            return 'skip', {}\n"
        if player.count(original_skip) != 1:
            raise ValueError("Unexpected idle dispatch")
        player = player.replace(
            original_skip,
            idle + "            from targeting import target_action\n"
            "            return target_action(obs, COLOR_NAME, hue_mask, component_boxes)\n",
        )
        additions.append("targeting")
    book = build_notebook(player)
    cells = book["cells"]
    for name in additions:
        module = (HERE / (name + ".py")).read_text()
        cells.insert(-2, code_cell(name, f"%%writefile {name}.py\n" + module))
    payload = encode(book)
    modules = dict(python_cells(json.loads(payload)))
    for name, body in modules.items():
        compile(body, name, "exec")
    output.mkdir(parents=True, exist_ok=False)
    stage = output / "modules"
    stage.mkdir()
    for name, body in modules.items():
        (stage / name).write_bytes(body)
    digest = sha256(payload).hexdigest()
    receipt = dict(mode=mode, release=RELEASE, notebook=digest, size=len(payload),
                   files={name: sha256(body).hexdigest() for name, body in modules.items()})
    (output / "build.json").write_text(json.dumps(receipt, indent=2) + "\n")
    (output / "sdcp-contest.ipynb").write_bytes(payload)
    print(mode, digest, len(payload), "bytes")


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("source", type=Path, help="Installed source from bar-redraw")
    cli.add_argument("output", type=Path)
    cli.add_argument("mode", choices=("control", "movement", "combined"))
    args = cli.parse_args()
    build(args.source.resolve(), args.output.resolve(), args.mode)
