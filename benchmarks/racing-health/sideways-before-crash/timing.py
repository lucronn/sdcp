"""Check the two-minute clocks, isolated replies, accepted keys and photographed life scores."""

from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
import sys

from choices import CASES, HERE, ROAD, SEED, registered
from experiment import read
from score import inspect_race, keys_at, parsed, steering, cards
from observe import inspect
from probe_results import timeline
from pair import save


def folders(root):
    repeats = read(HERE / "repeats.json") if (HERE / "repeats.json").is_file() else []
    for name in CASES:
        yield "first", name, root / "first" / name
        if name in repeats:
            yield "repeat", name, root / "repeat" / name


def pictured_window(folder, start, end, agent, score_reader):
    images = timeline(parsed(folder, "packets.jsonl"))
    readings = {}
    for frame in range(start, end + 1):
        key = images[frame]
        raw = (folder / "pictures" / (key + ".jpg")).read_bytes()
        assert sha256(raw).hexdigest() == key
        board = agent.track_image(raw)
        scene, score = score_reader(board)
        car = None
        if scene == "racing":
            colors = agent.race_colors(board)
            found = agent.track_player(colors.car, colors.filled)
            if found is not None:
                car = list(found)
        readings[str(frame)] = dict(picture=key, scene=scene, score=score, car=car)
    return readings


def life_end(race, life):
    index = life - 1
    if index < len(race["crash_frames"]):
        return dict(
            frame=race["crash_frames"][index], points=race["cards"][index], crashed=True
        )
    assert index == len(race["crash_frames"]) and race["final"] is not None
    return dict(frame=2400, points=race["final"], crashed=False)


def measure(root, original, parent, kit):
    sys.path[:0] = [str(parent), str(kit)]
    import agent
    from race_score import read_race_score

    builds = read(HERE / "builds.json")
    assert (
        sha256(Path(agent.__file__).read_bytes()).hexdigest()
        == builds["control"]["agent"]
    )
    labels = read(HERE / "labels.json")
    targets = read(HERE / "choices.json")
    assert registered(original) == targets
    baseline = inspect_race(
        original.parent,
        "release",
        builds["control"],
        labels,
        agent,
        read_race_score,
        road=ROAD,
        seed=SEED,
    )
    assert (
        baseline["complete"]
        and baseline["cards"] == [209, 208]
        and baseline["crash_frames"] == [758, 1517]
    )
    used = {c["score_crop"] for c, _ in cards(original)}
    attempts = {}
    chosen = {}
    for group, case, folder in folders(root):
        race = folder / (ROAD + "-player")
        host = read(folder / "host.json")
        assert (host["os"], host["machine"], host["case"]) == ("Linux", "x86_64", case)
        assert (
            host["stage"]["notebook"] == builds["control"]["notebook"]
            and host["stage"]["verified_files"] == 102
        )
        assert read(folder / "builds.json") == {"player": builds[case]}
        row = inspect_race(
            folder,
            "player",
            builds[case],
            labels,
            agent,
            read_race_score,
            road=ROAD,
            seed=SEED,
        )
        assert row["layout"] == baseline["layout"]
        used.update(c["score_crop"] for c, _ in cards(race))
        compare = steering(original, race)
        row["camera_comparison"] = compare
        ordinary = inspect(
            race, "player", replay_only=True, builds={"player": builds["control"]}
        )
        turns = parsed(race, "turns.jsonl")
        mismatches = []
        for normal, actual in zip(ordinary["choices"], turns, strict=True):
            assert (normal["frame"], normal["image"]) == (
                actual["frame"],
                actual["image_sha256"],
            )
            if normal["choice"] != [actual["tool"], actual["params"]]:
                mismatches.append(actual["frame"])
        row["ordinary_replay_differences"] = mismatches
        if case == "control":
            row["eligible"] = (
                row["complete"]
                and not mismatches
                and compare["differing_requests"] == compare["differing_pictures"] == 0
            )
        else:
            target = targets[case]
            frame, life = target["frame"], target["life"]
            actual = next((t for t in turns if t["frame"] == frame), {})
            receipt = next(
                (
                    p.get("last_action")
                    for p in parsed(race, "packets.jsonl")
                    if p["frame"] == frame + 4
                ),
                None,
            )
            queued = keys_at(race, frame)
            assert keys_at(original, frame) == target["original_keys"]
            row["intervention"] = dict(
                request=frame,
                first_scheduled_frame=frame + 4,
                first_possible_picture=frame + 5,
                expected_keys=target["replacement_keys"],
                accepted_keys=queued,
                received_frame=receipt.get("received_frame") if receipt else None,
            )
            prior = life - 1
            row["eligible"] = bool(
                row["complete"]
                and mismatches == [frame]
                and queued == target["replacement_keys"]
                and actual.get("image_sha256") == target["image"]
                and [actual.get("tool"), actual.get("params")] == target["replacement"]
                and compare["first_different_request"] == frame
                and compare["matched_prior_requests"] == frame // 4 - 1
                and compare["matched_prior_pictures"] >= frame + 4
                and row["cards"][:prior] == baseline["cards"][:prior]
                and row["crash_frames"][:prior] == baseline["crash_frames"][:prior]
            )
            if row["eligible"]:
                old, new = life_end(baseline, life), life_end(row, life)
                row["life"] = dict(
                    number=life,
                    original=old,
                    earlier=new,
                    change_frames=new["frame"] - old["frame"],
                    change_points=new["points"] - old["points"],
                    recovered=new["frame"] > old["frame"]
                    and new["points"] > old["points"],
                )
                row["window"] = {
                    role: pictured_window(
                        folder, frame - 8, old["frame"] + 6, agent, read_race_score
                    )
                    for role, folder in (("original", original), ("earlier", race))
                }
        name = group + "-" + case
        attempts[name] = row
        chosen[case] = name
    assert used == set(labels)
    return dict(
        original=baseline,
        attempts=attempts,
        selected_attempts=chosen,
        comparable=all(attempts[k]["eligible"] for k in chosen.values()),
    )


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    for k in ("root", "original", "parent", "kit"):
        parser.add_argument(k, type=Path)
    parser.add_argument("--check", action="store_true")
    a = parser.parse_args()
    result = measure(
        a.root.resolve(), a.original.resolve(), a.parent.resolve(), a.kit.resolve()
    )
    if a.check:
        assert result == read(HERE / "measurements.json")
    else:
        save(HERE / "measurements.json", result)
    print("All three runs comparable:", result["comparable"])
    for name, key in result["selected_attempts"].items():
        row = result["attempts"][key]
        print(name, row["eligible"], row.get("life"), row["crash_frames"], row["best"])
