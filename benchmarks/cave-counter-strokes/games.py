"""Check realized game decisions, original HUD samples, and the independent spending reports."""

from collections import Counter
from hashlib import sha256
import json
from runpy import run_path
import tarfile

from optical import (
    COLUMNS,
    FIELD_NAMES,
    HERE,
    development,
    field,
    glyphs,
    hud,
    load,
    readers,
)

BENCH = HERE.parent
SPEND = BENCH / "cave-building-spend"
FULL = BENCH / "cave-recipe/energy/full-battles"
base = run_path(str(FULL / "verify.py"))
pictures = base["picture_checks"]


def bank(name):
    out = {}
    with tarfile.open(HERE / "games" / (name + "-pictures.tar.xz"), "r|xz") as tape:
        for member in tape:
            raw = tape.extractfile(member).read()
            key = sha256(raw).hexdigest()
            assert member.name == key + ".jpg" and key not in out
            out[key] = raw
    return out


def brief(record, summary):
    practice = record["practice"]
    return dict(
        date=summary["date"],
        game_seconds=practice["game_s"],
        episode_wall_seconds=practice["rendering"]["episode_wall_s"],
        observed=summary["steps"],
        missing=summary["missed"],
        errors=summary["errors"],
        digs=summary["digs"],
        buildings=summary["buildings"],
        q_presses=practice["cave_builds"]["q_presses"],
        unconfirmed_orders=len(practice["cave_builds"]["unconfirmed"]),
        revisits=summary["purchased_site_revisits"],
        continuous_battle=base["survival"](record),
        cards=[
            r["card"] for r in practice["cave_survival"]["dialogs"] if r.get("card")
        ],
        organizer_score=summary["organizer_score"],
    )


def sample_turns(record):
    scheduled = 5
    for turn in record["turns"]:
        if turn["seconds"] >= scheduled:
            yield turn
            while scheduled <= turn["seconds"]:
                scheduled += 10


def compare_samples(name, record, originals, known, live_role="candidate"):
    labels = load(HERE / "labels.json")[name]
    parent, trial = readers()
    runtime = HERE / "readings"
    reports = [
        load(runtime / (name + "-" + role + ".json"))
        for role in ("parent", "candidate")
    ]
    ids = load(HERE / "identity.json")
    assert [r["agent"] for r in reports] == [
        ids["parent_agent"],
        ids["candidate_agent"],
    ]
    samples = []
    counts = Counter()
    policy = {p["frame"]: p for p in record["policy"]}
    for turn, label, old, new in zip(
        sample_turns(record), labels, *[r["samples"] for r in reports], strict=True
    ):
        f = turn["frame"]
        key = turn["image_sha256"]
        assert label["frame"] == old["frame"] == new["frame"] == f
        assert old["jpeg"] == new["jpeg"] == key
        ink = hud(originals[key])
        eligible = all(
            ink.crop((x, 0, x + 62, ink.height)).histogram()[255] >= 90
            for x in (14, 337, 656)
        )
        a, b = (
            [reader(ink, x) for x in COLUMNS] if eligible else None
            for reader in (parent, trial)
        )
        assert (a, b) == (old["balances"], new["balances"])
        live = policy[f]["balances"]
        if live:
            assert live[-1] == (b if live_role == "candidate" else a)
        counts["sampled_screens"] += 1
        counts["sampled_with_live_balance_read"] += bool(live)
        cases = []
        for i, printed in enumerate(label["printed"]):
            if printed is None:
                counts["unreadable_fields"] += 1
                continue
            before, after = (
                values[i] if values is not None else None for values in (a, b)
            )
            counts["readable_fields"] += 1
            counts["parent_correct"] += before == printed
            counts["trial_correct"] += after == printed
            if before != after or after != printed:
                mask = ink.crop((COLUMNS[i], 0, COLUMNS[i] + 80, ink.height))
                shapes = glyphs(mask)
                changed = (
                    [k for k, u, v in zip(shapes, str(before), str(after)) if u != v]
                    if len(shapes) == len(str(before)) == len(str(after))
                    else []
                )
                cases.append(
                    dict(
                        field=FIELD_NAMES[i],
                        printed=printed,
                        parent=before,
                        trial=after,
                        mask=sha256(mask.tobytes()).hexdigest(),
                        changed_glyphs=changed,
                        all_changed_glyphs_outside_development=bool(changed)
                        and not (known & set(changed)),
                    )
                )
        samples.append(
            dict(
                frame=f,
                seconds=turn["seconds"],
                jpeg=key,
                printed=label["printed"],
                parent=a,
                trial=b,
                cases=cases,
            )
        )
    return dict(counts=dict(counts), screens=samples)


def compare(name, old_dir, old_name, known):
    folder = HERE / "games"
    older, record = [
        base["read"](p / (stem + ".json.gz"))
        for p, stem in ((old_dir, old_name), (folder, name))
    ]
    original = bank(name)
    parent = base["summarize"](
        old_name, games=old_dir, identity=HERE / "identity.json", role="parent"
    )
    trial = base["summarize"](
        name, games=folder, identity=HERE / "identity.json", role="candidate"
    )
    assert (
        parent["date"] == trial["date"]
        and older["practice"]["minutes"] == record["practice"]["minutes"]
    )
    turns = {t["frame"]: t for t in record["turns"]}
    policy = {p["frame"]: p for p in record["policy"]}

    def payment_picture(t):
        scene, board, ink = pictures["read_scene"](original[t["image_sha256"]])
        assert scene == "battle"
        return board, [pictures["read_number"](ink, x, practice=True) for x in COLUMNS]

    payments = [
        pictures["payment"](v, turns, policy, payment_picture)
        for v in record["practice"]["cave_builds"]["verified"]
    ]
    survival = base["survival"](record)
    for frame in (survival["start_frame"], survival["end_frame"]):
        assert (
            pictures["read_scene"](original[turns[frame]["image_sha256"]])[0]
            == "battle"
        )
    for card in record["practice"]["cave_survival"]["dialogs"]:
        if card.get("card"):
            t = turns[card["frame"]]
            assert t["cave_card"] == card["card"] and t["image_sha256"] in original
    fork = base["comparison"](older, record)
    reads = [p for p in record["policy"] if p["balances"]]
    by_old = {p["frame"]: p for p in older["policy"]}
    old_turns = {p["frame"]: p for p in older["turns"]}
    first_dig = None
    if name == "mac-september":
        fork_turn = fork["first_difference"]
        frame = fork_turn["frame"]
        assert fork_turn == fork["first_changed_action"] and fork_turn["same_picture"]
        previous = [p for p in record["turns"] if p["frame"] < frame]
        assert len(previous) == frame // turns[frame]["grid_frames"] - 1
        assert all(
            p["image_sha256"] == old_turns[p["frame"]]["image_sha256"]
            and (p["tool"], p["params"])
            == (old_turns[p["frame"]]["tool"], old_turns[p["frame"]]["params"])
            for p in previous
        )
        outcome = turns[frame]["dig_outcome"]
        assert (
            outcome == old_turns[frame]["dig_outcome"]
            and outcome["outcome"] == "excavated"
        )
        digest = sha256((HERE / "first-dig.png").read_bytes()).hexdigest()
        assert (
            record["images"][outcome["image"]]
            == older["images"][outcome["image"]]
            == digest + ".png"
        )
        assert all(
            turns[p["frame"]]["image_sha256"] == p["sha256"]
            for p in outcome["pictures"]
        )
        next_control = next(
            t for t in older["turns"] if t["frame"] >= frame and t["tool"] != "skip"
        )
        assert (turns[frame]["tool"], turns[frame]["params"]) == (
            next_control["tool"],
            next_control["params"],
        )
        first_dig = dict(
            identical_previous=len(previous),
            seconds=turns[frame]["seconds"],
            parent_read=by_old[frame]["balances"][-1],
            trial_read=policy[frame]["balances"][-1],
            stone_sequence=[p["stone"] for p in outcome["pictures"]],
            image=digest,
            parent_next_action_s=next_control["seconds"],
            trial_next_action_s=turns[frame]["seconds"],
        )
        raw = (HERE / "next-site.jpg").read_bytes()
        next_key = sha256(raw).hexdigest()
        offer = next(
            p
            for p in record["policy"]
            if p["frame"] > frame and p["balances"] and p["picture"] == next_key
        )
        assert turns[offer["frame"]]["image_sha256"] == next_key
        scene, board, _ = pictures["read_scene"](raw)
        order = offer["before"]
        point = order["hover"] or order["point"]
        assert scene == "battle" and order["action"] == "inspect site"
        assert offer["held"]["pointer"] == [
            round(point[0] * 1600 / 960),
            round(point[1] * 900 / 540),
        ]
        assert (
            pictures["cave_tooltip"](board, point, (8, 34), pictures["CAVE_SITE"])
            == "site"
        )
        assert (
            pictures["cave_tooltip"](board, point, (64, 56), pictures["CAVE_RECIPES"])
            is None
        )
        full_recipe = run_path(str(BENCH / "cave-recipe/generator.py"))[
            "printed_generator"
        ]
        assert full_recipe(board, point) and offer["action"]["tool"] == "move"
        _, iron, stone = offer["balances"][-1]
        assert iron >= 1 and stone >= 6
        first_dig["next_offer"] = dict(
            seconds=offer["seconds"],
            picture=next_key,
            site=order["point"],
            iron=iron,
            stone=stone,
            printed="generator",
            action=offer["action"]["tool"],
        )
    shared_read = []
    for item in reads:
        f = item["frame"]
        old = by_old.get(f)
        if (
            old
            and old["balances"]
            and turns[f]["image_sha256"] == old_turns[f]["image_sha256"]
            and old["balances"][-1] != item["balances"][-1]
        ):
            shared_read.append(
                dict(
                    frame=f,
                    seconds=item["seconds"],
                    source=turns[f]["image_sha256"],
                    parent=old["balances"][-1],
                    trial=item["balances"][-1],
                )
            )
    result = dict(
        installed=brief(older, parent),
        trial=brief(record, trial),
        comparison=fork,
        first_dig_fork=first_dig,
        same_picture_changed_balance_reads=len(shared_read),
        first_changed_read=next(iter(shared_read), None),
        payments=payments,
        samples=compare_samples(name, record, original, known),
    )
    if old_dir == folder:
        result["installed_samples"] = compare_samples(
            old_name, older, bank(old_name), known, "parent"
        )
    return result


def verify():
    prior = {
        glyphs(field(path.read_bytes(), x))[index]
        for path, x, _, index in development()
    }
    return {
        name: compare(name, folder, stem, prior)
        for name, folder, stem in (
            ("mac-september", FULL / "games", "mac-control"),
            ("mac-march", SPEND / "games", "mac-parent"),
            ("linux-march", SPEND / "games", "linux-parent"),
            ("linux-repeat", HERE / "games", "linux-control"),
        )
    }


if __name__ == "__main__":
    print(json.dumps(verify(), indent=2))
