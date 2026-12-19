"""Check both ten-minute trials against the previously recorded ten-minute comparison."""

import json
from measure_pocket import HERE, PREVIOUS, long_game, screen
from audit import contents


def shared_start(short_path, long_path):
    def rows(path):
        files = contents(path)
        return {
            r["frame"]: r for r in map(json.loads, files["turns.jsonl"].splitlines())
        }

    a, b = rows(short_path), rows(long_path)
    last = max(a)
    matches = 0
    first = None
    for frame in range(4, last + 1, 4):
        x, y = a.get(frame), b.get(frame)
        if (
            x is None
            or y is None
            or any(x[k] != y[k] for k in ("tool", "params", "image_sha256"))
        ):
            first = frame
            break
        matches += 1
    return dict(
        shared_prefix=matches,
        first_missing_or_different_frame=first,
        scheduled_through_four_minutes=1199,
    )


def check():
    rules = json.loads((HERE / "protocol.json").read_bytes())
    frozen = json.loads((HERE / "identity.json").read_bytes())
    previous = json.loads((PREVIOUS / "paired.json").read_bytes())
    pairs = {}
    starts = {}
    for layout, setting in rules["settings"].items():
        parent = previous[layout]["trial"]
        trial = long_game(HERE / f"ten-{layout}.tar.xz", setting, frozen, 600)
        assert (
            parent["notebook"] == frozen["parent"]
            and parent["seed"] == trial["seed"]
            and parent["opening"] == trial["opening"]
        )
        assert parent["seconds"] == trial["seconds"] == 600
        starts[layout] = shared_start(
            HERE / f"trial-{layout}.tar.xz", HERE / f"ten-{layout}.tar.xz"
        )
        pairs[layout] = dict(
            control={
                k: parent[k]
                for k in (
                    "notebook",
                    "seed",
                    "seconds",
                    "pickups",
                    "maximum_body",
                    "pictured_resets",
                    "missing_decisions",
                )
            },
            trial=trial,
        )
    verdict = screen(pairs)
    return dict(
        pairs=pairs,
        short_run_prefixes=starts,
        registered_measures=verdict["criteria"],
        eligible_for_ordinary_qualification=all(verdict["criteria"].values()),
    )


if __name__ == "__main__":
    print(json.dumps(check(), indent=2))
