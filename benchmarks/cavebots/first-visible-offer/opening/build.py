"""Build two attribution notebooks by changing one purchase condition in the published notebook."""
from hashlib import sha256
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ORIGINAL = "        if self.active and order and order.action == 'inspect site' and now > self.last and 0 < now - order.time < self.site_wait:\n"
WINDOWS = {"opening": "not self.built", "later": "self.built"}


def notebooks(parent, output):
    data = parent.read_bytes()
    expected = json.loads((HERE.parent / "package.json").read_bytes())["notebook"]
    if sha256(data).hexdigest() != expected:
        raise ValueError("Expected the published first-visible-offer notebook")
    output.mkdir(parents=True, exist_ok=True)
    result = {}
    for name, condition in WINDOWS.items():
        book = json.loads(data)
        cell, = [cell for cell in book["cells"] if cell["id"] == "agent"]
        lines = cell["source"]
        assert lines[0].strip() == "%%writefile agent.py" and lines.count(ORIGINAL) == 1
        index = lines.index(ORIGINAL)
        lines[index] = ORIGINAL.replace("if self.active and", f"if {condition} and self.active and", 1)
        compile("".join(lines[1:]), "agent.py", "exec")
        encoded = (json.dumps(book, ensure_ascii=False, indent=1) + "\n").encode()
        restored = json.loads(encoded)
        restored_cell, = [c for c in restored["cells"] if c["id"] == "agent"]
        restored_cell["source"][index] = ORIGINAL
        assert restored == json.loads(data)
        (output / (name + ".ipynb")).write_bytes(encoded)
        result[name] = sha256(encoded).hexdigest()
    return result


if __name__ == "__main__":
    print(json.dumps(notebooks(Path(sys.argv[1]), Path(sys.argv[2])), indent=2))
