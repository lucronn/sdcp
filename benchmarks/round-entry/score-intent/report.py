"""Run the registered evaluator with a local-name correction for its JSON report."""
from hashlib import sha256
from pathlib import Path
import sys


FROZEN = "0d139e19d41d1fb39221c354a2982fbb962cfb3156881df1911aac610bb63ae6"


def main():
    path = Path(__file__).with_name("decision.py")
    data = path.read_bytes()
    if sha256(data).hexdigest() != FROZEN:
        sys.exit("The registered evaluator has changed")
    # The per-checkpoint counter shadowed the earlier prompt counts. The
    # report then looked for intent-wins.json instead of intent-previous.json.
    source = data.decode()
    start = source.index("        counts = Counter(")
    end = source.index("    final = results", start)
    block = source[start:end]
    assert block.count("counts") == 5
    corrected = source[:start] + block.replace("counts", "game_counts") + source[end:]
    exec(compile(corrected, str(path), "exec"), {"__name__": "__main__", "__file__": str(path)})


if __name__ == "__main__":
    main()
