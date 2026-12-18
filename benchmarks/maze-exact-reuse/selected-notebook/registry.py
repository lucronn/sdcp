"""Read the selected link and the digest of each editable filter source."""

import json
import sys
from hashlib import sha256
from pathlib import Path


def snapshot(project):
    link = project / "runs/verified-notebooks/current.ipynb"
    target = link.readlink()
    selected = sha256(link.read_bytes()).hexdigest()
    assert target == Path("by-sha256") / (selected + ".ipynb")
    cells = {cell["id"]: cell for cell in json.loads(link.read_bytes())["cells"]}
    modules = {}
    for label, name in (("agent", "agent.py"), ("jpeg-rows-module", "jpeg_rows.py")):
        magic, source = "".join(cells[label]["source"]).split("\n", 1)
        assert magic == "%%writefile " + name
        modules[name] = sha256(source.encode()).hexdigest()
    return dict(
        notebook=selected,
        target=str(target),
        selected_modules=modules,
        editable={
            name: sha256((project / name).read_bytes()).hexdigest()
            for name in ("agent.py", "jpeg_rows.py", "jpeg_rows.c")
        },
    )


if __name__ == "__main__":
    print(json.dumps(snapshot(Path(sys.argv[1])), indent=2))
