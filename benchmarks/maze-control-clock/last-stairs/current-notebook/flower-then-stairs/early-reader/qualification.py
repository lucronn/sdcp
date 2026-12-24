"""Check both notebooks, the six registered native pairs and the allowed repeats."""

from argparse import ArgumentParser
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent


def read(path):
    return json.loads(path.read_bytes())


def paired_outcomes(folder, boards):
    builds = read(HERE / "builds.json")
    attempts = {}
    for name, (setup, seconds) in boards.items():
        history = {}
        for attempt in ("first", "repeat"):
            pair = folder / attempt / name
            if attempt == "repeat" and history["first"]["complete_clock"]:
                if pair.exists():
                    raise ValueError(f"Repeat of a complete pair on {name}")
                break
            row, host = read(pair / "scores.json"), read(pair / "host.json")
            archive = read(pair / "archive.json")
            if (row["date"], row["order"], host["order"]) != (
                setup["date"],
                setup["order"],
                setup["order"],
            ):
                raise ValueError(f"Unexpected board or order on {name}")
            expected_host = (
                ("Darwin", "arm64") if name == "january" else ("Linux", "x86_64")
            )
            if (host["os"], host["machine"]) != expected_host:
                raise ValueError(f"Unexpected native host on {name}")
            comparison = row["comparison"]
            roles = ("release", "trial")
            assert all(
                comparison[r]["notebook"] == builds[r]["notebook"] for r in roles
            )
            if row["complete_clock"]:
                for r in roles:
                    arm = comparison[r]
                    if (
                        arm["decisions"],
                        arm["accepted_replies"],
                        arm["drawn_game_frames"],
                    ) != (seconds * 5 - 1, seconds * 5 - 1, seconds * 20):
                        raise ValueError(
                            f"Complete clock contradicts native receipts on {name}"
                        )
            history[attempt] = dict(
                valid=row["valid_comparison"],
                complete_clock=row["complete_clock"],
                archive=archive["sha256"],
                run=host["run"],
                os=host["os"],
                scores={
                    r: comparison[r]["best"]["score"] if comparison[r]["best"] else None
                    for r in roles
                },
                turns={r: comparison[r]["decisions"] for r in roles},
                first_different_control=(
                    comparison["first_different_control"] or {}
                ).get("frame"),
                walls={
                    r: (row["settled_first_floor"][r] or {}).get("walls_sha256")
                    for r in roles
                },
            )
            if (
                not row["complete_clock"]
                and attempt == "first"
                and not (folder / "repeat" / name).is_dir()
            ):
                raise ValueError(f"Pending paired repeat on {name}")
        attempts[name] = history
    selected = {
        n: ("repeat" if "repeat" in a else "first") for n, a in attempts.items()
    }
    chosen = {n: attempts[n][group] for n, group in selected.items()}
    delta = {
        n: a["scores"]["trial"] - a["scores"]["release"]
        if all(x is not None for x in a["scores"].values())
        else None
        for n, a in chosen.items()
    }
    return dict(notebooks=builds, attempts=attempts, chosen=selected, deltas=delta)


def registered(schedule):
    return {
        name: (setup, schedule["seconds"]) for name, setup in schedule["boards"].items()
    }


def qualify(folder):
    short = registered(read(HERE / "short.json"))
    january = registered(read(HERE.parent / "january-schedule.json"))
    result = paired_outcomes(folder, {**january, **short})
    delta = result["deltas"]
    chosen = {n: result["attempts"][n][group] for n, group in result["chosen"].items()}
    fresh = chosen["march"]["walls"]["release"]
    checks = dict(
        six_valid_pairs=all(a["valid"] for a in chosen.values()),
        march_distinct=bool(fresh)
        and all(chosen[n]["walls"]["release"] != fresh for n in chosen if n != "march"),
        january_gain=delta["january"] is not None and delta["january"] >= 123,
        short_boards_hold=all(delta[n] is not None and delta[n] >= 0 for n in short),
        may_or_november_gain=any(
            delta[n] is not None and delta[n] > 0 for n in ("may", "november")
        ),
    )
    return dict(
        **result,
        checks=checks,
        eligible_for_stock=all(checks.values()),
    )


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("folder", type=Path, nargs="?", default=HERE / "native")
    p.add_argument("--write", action="store_true")
    p.add_argument(
        "--short",
        action="store_true",
        help="Report the five Ubuntu boards as a separate checkpoint",
    )
    a = p.parse_args()
    if a.short:
        result = paired_outcomes(a.folder, registered(read(HERE / "short.json")))
        output = HERE / "ubuntu.json"
    else:
        result = qualify(a.folder)
        output = HERE / "qualification.json"
    if a.write:
        output.write_text(json.dumps(result, indent=2) + "\n")
    elif result != read(output):
        raise ValueError("The maze qualification differs")
    print(json.dumps(result["deltas"] if a.short else result["checks"], indent=2))
