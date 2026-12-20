"""Compare repeat court play and the four public games with the preceding notebook."""
from pathlib import Path
import json
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from measure import linux_digits, measure
from boards import digits
from check_circuits import circuit, compare


def check(folder, host="mac"):
    ids = json.loads((HERE / "identity.json").read_bytes())
    previous = HERE.parent / "qualified" / host
    labels = linux_digits() if host == "linux" else digits()
    games = {}
    for mode in ("mouse", "a", "b"):
        old, old_images, old_actions = measure(previous / ("trial-" + mode + ".tar.xz"), mode, "baseline", labels, ids)
        new, new_images, new_actions = measure(folder / ("trial-" + mode + ".tar.xz"), mode, "trial", labels, ids)
        same_images = old_images == new_images
        same_actions = old_actions == new_actions
        expected_control = (new["tools"].get("move") == 5 and new["returns"] == old["returns"] and
                            new["clears"] == old["clears"]) if mode == "mouse" else same_actions
        games[mode] = dict(pictures=len(new_images), turns=new["turns"], identical_images=same_images,
                           identical_actions=same_actions, tools=new["tools"], passed=bool(
                               same_images and expected_control and new["turns"]==149 and
                               not any(new[k] for k in ("refused","dropped","replaced"))))
    old, old_actions = circuit(previous / "stock.tar.xz", ids["parent"])
    new, new_actions = circuit(folder / "stock.tar.xz", ids["candidate"])
    details = compare(old_actions, new_actions)
    stock = {}
    for game, row in new["games"].items():
        counts = details[game]
        passed = (row["outcome"] == old["games"][game]["outcome"] and
                  counts["same_move"] == counts["same_picture"] == row["turns"] == 149 and
                  not any(row[k] for k in ("refused", "dropped", "errors", "missed")))
        stock[game] = dict(turns=row["turns"], same_moves=counts["same_move"], same_pictures=counts["same_picture"],
                           outcome=row["outcome"], passed=bool(passed and old["games"][game]["seed"]==row["seed"]))
    return dict(host=host, baseline=ids["parent"], candidate=ids["candidate"], external=games, stock=stock,
                passed=all(r["passed"] for r in [*games.values(), *stock.values()]))


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--host", choices=("mac", "linux"), default="mac")
    args = parser.parse_args()
    print(json.dumps(check(args.folder, args.host), indent=2))
