"""Check where the frozen notebook first leaves each previously recorded driving history."""

from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "fractional-car-health"))
from road_results import action, camera, parsed, read, save


def prefix(path):
    import agent

    assert (
        sha256(Path(agent.__file__).read_bytes()).hexdigest()
        == read(HERE / "builds.json")["trial"]["agent"]
    )
    observed = camera(path)
    turns = parsed(path, "turns.jsonl")
    assert len(turns) == 599
    driver = agent.Agent()
    for i, turn in enumerate(turns):
        packet, catalog = observed(turn["frame"])
        reply = action(driver, packet, catalog)
        own = [turn["tool"], turn["params"]]
        if own != reply:
            return dict(
                matched=i,
                decisions=len(turns),
                first=turn["frame"],
                image=sha256(packet["image"]).hexdigest(),
                recorded=own,
                proposed=reply,
            )
    return dict(matched=len(turns), decisions=len(turns), first=None)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for n in ("ubuntu_control", "ubuntu_clean", "mac_clean", "player", "kit"):
        cli.add_argument(n, type=Path)
    cli.add_argument("--write", action="store_true")
    args = cli.parse_args()
    sys.path[:0] = [str(args.player.resolve()), str(args.kit.resolve())]
    out = {
        k: prefix(getattr(args, k))
        for k in ("ubuntu_control", "ubuntu_clean", "mac_clean")
    }
    if args.write:
        save(HERE / "prior-cameras.json", out)
    elif out != read(HERE / "prior-cameras.json"):
        raise ValueError("The earlier driving prefixes differ")
    print(out)
