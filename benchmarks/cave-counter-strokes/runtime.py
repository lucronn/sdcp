"""Read each scheduled, original game picture through an extracted contestant."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys


def run(runtime, samples, identities):
    sys.path.insert(0, str(runtime.resolve()))
    import agent

    source = sha256(Path(agent.__file__).read_bytes()).hexdigest()
    assert source in (identities["candidate_agent"], identities["parent_agent"])
    manager = agent.CaveManager()
    rows = []
    for path in sorted(samples.glob("*.jpg")):
        data = path.read_bytes()
        image = agent.cave_image(data, bands=True, resource_first=True)
        values = manager.read_balances(image)
        rows.append(
            dict(frame=int(path.stem), jpeg=sha256(data).hexdigest(), balances=values)
        )
    assert rows
    return dict(agent=source, samples=rows)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("runtime", type=Path)
    p.add_argument("samples", type=Path)
    p.add_argument(
        "--identity", type=Path, default=Path(__file__).with_name("identity.json")
    )
    args = p.parse_args()
    print(
        json.dumps(
            run(args.runtime, args.samples, json.loads(args.identity.read_bytes())),
            indent=2,
        )
    )
