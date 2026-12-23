"""Reconcile every native response, applied intervention and photographed life against both parents."""

import argparse
from functools import lru_cache
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from choices import original, keys_at, measure, parsed, road_digest
from runner import HERE, HEALTH, ROLES, IDS, PARENTS, SUITE, CASES, read, save
from pair import inspect

sys.path.insert(0, str(HEALTH / "right-turn-clearance"))
from score import cards, inspect_race, steering
from assess import timeline

digest_road = lru_cache(maxsize=32000)(road_digest)


def attempts(root):
    for case in CASES:
        yield "first", case, root / "first" / case
    if (HERE / "repeats.json").exists():
        for case in read(HERE / "repeats.json"):
            yield "repeat", case, root / "repeat" / case


def following(race, reference, frame):
    a, b = [timeline(parsed(folder, "packets.jsonl")) for folder in (race, reference)]
    # Compare what the game actually received at each decision, including the next ordinary turn.
    responses = [
        {r["frame"]: (r["tool"], r["params"]) for r in parsed(folder, "turns.jsonl")}
        for folder in (race, reference)
    ]
    shared_ticks = sorted(k for k in responses[0].keys() & responses[1] if k >= frame)
    different = [k for k in shared_ticks if responses[0][k] != responses[1][k]]
    first_diff = None
    count = 0
    last = min(max(a), max(b))
    for tick in range(frame, last + 1):
        if tick not in a or tick not in b:
            break
        if a[tick] != b[tick] and digest_road(race, a[tick]) != digest_road(
            reference, b[tick]
        ):
            if first_diff is None:
                first_diff = tick
        else:
            count += 1
    return dict(
        start=frame,
        last_compared=tick if tick in a and tick in b else tick - 1,
        first_different=first_diff,
        equal_frames=count,
        compared_replies=len(shared_ticks),
        equal_replies=len(shared_ticks) - len(different),
        first_different_reply=next(iter(different), None),
    )


def evaluate(role, root, roots, players):
    sys.path[:0] = [str(players / role), str(players / "kit")]
    import agent
    from race_score import read_race_score

    assert sha256(Path(agent.__file__).read_bytes()).hexdigest() == IDS[role]["agent"]
    other = "trial" if role == "release" else "release"
    choices = read(HERE / "choices.json")
    labels = read(HERE / "labels.json")
    pins = read(HERE / "builds.json")
    selected_source = read(PARENTS[role] / "release.json")
    used = set()

    def score(folder, recorded_role, ids, case, road):
        race = folder / (case + "-" + recorded_role)
        used.update(card["score_crop"] for card, _ in cards(race))
        return inspect_race(
            folder,
            recorded_role,
            ids,
            labels,
            agent,
            read_race_score,
            road=case,
            seed=SUITE["roads"][road]["seed"],
        )

    bases = {}
    original_scores = {}
    for n in SUITE["roads"]:
        bases[n] = {k: original(r, k, n) / (n + "-trial") for k, r in roots.items()}
        row = score(bases[n][role].parent, "trial", IDS[role], n, n)
        previous = read(PARENTS[role] / "primary.json")["roads"][n]["trial"]
        assert all(
            row[k] == previous[k]
            for k in (
                "best",
                "cards",
                "crash_frames",
                "controls",
                "layout",
                "final",
                "complete",
            )
        )
        original_scores[n] = row
    captured = {}
    for group, case, folder in attempts(root):
        n = case.split("-")[0]
        race = folder / (case + "-" + role)
        host = read(folder / "host.json")
        assert (
            host["os"] == "Linux"
            and host["machine"] == "x86_64"
            and list(host["order"]) in [list(ROLES), list(reversed(ROLES))]
        )
        assert (
            host["order"][0] == CASES[case][2]
            and host["stage"]["verified_files"] == 102
        )
        assert all(
            host["stage"][k] == selected_source[k] for k in ("source", "notebook")
        )
        assert read(folder / "builds.json") == pins[case]
        row = score(folder, role, pins[case][role], case, n)
        assert row["layout"] == original_scores[n]["layout"]
        actual = {r["frame"]: r for r in parsed(race, "turns.jsonl")}
        # Replay the unmodified parent here, including the actual intervened keys on its input timeline.
        natural = inspect(race, role, replay_only=True, builds=IDS)["choices"]
        assert len(natural) == len(actual) == row["controls"]
        forced = SUITE["cases"][case]
        programs = {}
        ordinary_count = unchanged = 0
        for step in natural:
            f = step["frame"]
            turn = actual[f]
            pictured = turn["image_sha256"]
            assert pictured == step["image"]
            sent = [turn["tool"], turn["params"]]
            if f not in forced:
                ordinary_count += 1
                unchanged += sent == step["choice"]
            if str(f) in choices[n]:
                expected = choices[n][str(f)]
                applied = keys_at(race, f)
                programs[str(f)] = dict(
                    picture=pictured,
                    own_registered_picture=pictured == expected[role]["picture"],
                    expected_road=road_digest(race, pictured) == expected[role]["road"],
                    natural=step["choice"],
                    sent=sent,
                    applied=applied,
                    forced=f in forced,
                    matches_other=sent == expected[other]["action"]
                    and applied == expected[other]["applied"],
                    matches_own=sent == expected[role]["action"]
                    and applied == expected[role]["applied"],
                )
        path = steering(bases[n][role], race)
        if forced:
            first = forced[0]
            prefix = (
                path["first_different_request"] == first
                and path["matched_prior_requests"] == first // 4 - 1
                and path["matched_prior_pictures"]
                >= choices[n][str(first)]["first_possible_effect"] - 1
            )
        else:
            prefix = path["differing_requests"] == path["differing_pictures"] == 0
        accepted = all(
            str(f) in programs
            and programs[str(f)]["own_registered_picture"]
            and programs[str(f)]["expected_road"]
            and programs[str(f)]["matches_other"]
            for f in forced
        )
        if forced and str(forced[0]) in programs:
            accepted = (
                accepted
                and programs[str(forced[0])]["natural"]
                == choices[n][str(forced[0])][role]["action"]
            )
        frame = SUITE["roads"][n]["frames"][0]
        start = next((f for f in sorted(actual) if f >= frame), None)
        follow = (
            {k: following(race, base, start) for k, base in bases[n].items()}
            if start is not None
            else {}
        )
        captured[group + "/" + case] = dict(
            race=row,
            programs=programs,
            ordinary_ticks=ordinary_count,
            matched_ordinary=unchanged,
            parent_prefix=prefix,
            applied=accepted,
            eligible=row["complete"]
            and prefix
            and accepted
            and unchanged == ordinary_count,
            vs_parent=path,
            road_after_rejoin=follow,
        )
    from queued_keys import next_reply

    repeated = read(HERE / "repeats.json") if (HERE / "repeats.json").exists() else []
    program_only = {}
    for road, recorded in SUITE["roads"].items():
        case = road + "-first"
        group = "repeat" if case in repeated else "first"
        folder = root / group / case / (case + "-" + role)
        # Test only the next naturally chosen reply. The run that forced both replies cannot answer this.
        program_only[road] = next_reply(
            agent, bases[road][role], folder, recorded["frames"][0] + 4
        )
    return dict(
        parents=original_scores,
        cases=captured,
        used_labels=sorted(used),
        next_reply=program_only,
    )


def result(root, roots, players):
    assert measure(roots) == read(HERE / "choices.json")
    with TemporaryDirectory() as temp:
        records = {}
        for role in ROLES:
            p = Path(temp) / (role + ".json")
            subprocess.run(
                [
                    sys.executable,
                    __file__,
                    root,
                    *roots.values(),
                    players,
                    "--role",
                    role,
                    "--output",
                    p,
                ],
                check=True,
            )
            records[role] = read(p)
    assert set().union(*(set(v["used_labels"]) for v in records.values())) == set(
        read(HERE / "labels.json")
    )
    repeated = read(HERE / "repeats.json") if (HERE / "repeats.json").exists() else []
    missing = [
        c
        for c in CASES
        if any(
            not r["cases"]["first/" + c]["race"]["complete"] for r in records.values()
        )
    ]
    assert set(repeated) == set(missing)
    retained = {
        case: {
            role: r["cases"][("repeat/" if case in repeated else "first/") + case]
            for role, r in records.items()
        }
        for case in CASES
    }
    conclusions = {}
    for case, rows in retained.items():
        n = case.split("-")[0]
        controls = retained[n + "-control"]
        eligible = all(x["eligible"] for x in [*rows.values(), *controls.values()])
        outcomes = {}
        for role, r in rows.items():
            race = r["race"]
            outcomes[role] = dict(
                best=race["best"],
                crashes=len(race["crash_frames"]),
                first_end=(race["crash_frames"] + [2400])[0],
                first_life=(race["cards"] + [race["final"]])[0],
                total=race["total"],
            )
        conclusions[case] = dict(eligible=eligible, roles=outcomes)
    for r in records.values():
        del r["used_labels"]
    return dict(records=records, conclusions=conclusions)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for k in ("captures", "stripe", "edge", "players"):
        p.add_argument(k, type=Path)
    p.add_argument("--role", choices=ROLES)
    p.add_argument("--output", type=Path)
    p.add_argument("--check", action="store_true")
    args = p.parse_args()
    root = args.captures.resolve()
    players = args.players.resolve()
    roots = dict(release=args.stripe.resolve(), trial=args.edge.resolve())
    if args.role:
        save(args.output, evaluate(args.role, root, roots, players))
    else:
        data = result(root, roots, players)
        if args.check:
            assert data == read(HERE / "results.json")
        else:
            save(HERE / "results.json", data)
        print(data["conclusions"])
