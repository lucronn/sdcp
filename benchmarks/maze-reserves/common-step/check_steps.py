"""Replay the installed notebooks and reconcile early arrows against the camera and receipts."""
from hashlib import sha256
import json
from pathlib import Path
import sys
import tarfile
from unittest.mock import patch

from route_check import check_route

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "harvest-step"))
from verify_departure import OFFSETS, compare_progress, paid_state, witnessed
from fresh import compare_pair, measure_boards, read, run_series
from series import restore_member
from check import turns


def observe(agent, events):
    follow = agent.DungeonNavigator.flower_action

    def track(nav, obs, cells, hud):
        pair = nav.corridor
        reply = follow(nav, obs, cells, hud)
        if reply in OFFSETS:
            assert pair.sent and reply == pair.second_key and obs.frame == pair.frame + 4
            events.append(dict(frame=obs.frame, jpeg=sha256(obs.image).hexdigest(),
                               start=pair.state[1], middle=pair.middle, end=pair.end,
                               key=reply, flower=pair.flower, board=pair.board))
        elif pair.sent:
            event = events[-1]
            assert event["frame"] == pair.frame + 4
            if nav.corridor is pair and pair.saw_middle:
                event["middle_frame"] = obs.frame
            elif reply is None:
                event["confirmed_frame"] = obs.frame
            else:
                event["cancelled_frame"] = obs.frame
        return reply

    return patch.object(agent.DungeonNavigator, "flower_action", track)


def verify_event(rows, event):
    index = event["frame"] // 4 - 1
    order, sent, middle, last = rows[index-1:index+3]
    assert sent["frame"] == event["frame"] and sent["image_sha256"] == event["jpeg"]
    assert sent["key"] == event["key"] and order["key"] in OFFSETS
    start, floor, food, charge = paid_state(order)
    assert charge >= 10 and paid_state(sent) == paid_state(order)
    via = start + OFFSETS[order["key"]]
    end = via + OFFSETS[sent["key"]]
    assert (start, via, end) == (event["start"], event["middle"], event["end"])
    assert witnessed(order, sent) and witnessed(sent, middle) and witnessed(middle, last)
    board = order["maze_tiles"]
    assert board == sent["maze_tiles"] == event["board"]
    proof = check_route(board, start, via, end, event["flower"])
    after = middle.get("maze_tiles") or ""
    pickup = after[end:end+1] == "f"
    expected = (via, floor, food+1, min(49, charge+9)) if pickup else (end, floor, food, charge-2)
    confirmed = (middle["tool"] == "skip" and event.get("middle_frame") == middle["frame"]
                 and paid_state(middle) == (via, floor, food, charge-1)
                 and event.get("confirmed_frame") == last["frame"] and paid_state(last) == expected)
    return dict(issued=sent["frame"], first=order["key"], second=sent["key"],
                seconds=sent["seconds"], floor=floor, charge=charge, food=food, start=start,
                middle=via, end=end, flower=event["flower"], route=proof, jpeg=event["jpeg"],
                intermediate=paid_state(middle), pickup=pickup, observed=paid_state(last),
                outcome_frame=last["frame"], outcome_jpeg=last["image_sha256"], confirmed=confirmed)


def score_history(left, right):
    """Compare best visible scores on each shared tick, including repeated attempts."""
    ahead = behind = tied = 0
    checkpoints = {}
    selected = trial = 0
    for a, b in zip(left, right, strict=True):
        assert a["frame"] == b["frame"]
        selected = max(selected, (a.get("hud") or {}).get("score", 0))
        trial = max(trial, (b.get("hud") or {}).get("score", 0))
        if selected < trial:
            ahead += 1
        elif selected > trial:
            behind += 1
        else:
            tied += 1
        # The organizer does not deliver the frame on which a clock ends.
        boundary = a["frame"] + 4
        if boundary % 600 == 0:
            checkpoints[boundary // 20] = dict(selected=selected, trial=trial)
    return dict(ahead=ahead, behind=behind, tied=tied, before_second=checkpoints)


def compare(selected, trial, events):
    pair = compare_pair(selected, trial, events)
    left, right = selected[0], trial[0]
    steps = [verify_event(right, event) for event in events]
    change = pair["first_change"]
    if change:
        assert change["frame"] == steps[0]["issued"] and change["selected"] == ("skip", {})
        assert change["trial"] == ("press_key", {"key": steps[0]["second"]})
        assert change["jpeg"] == steps[0]["jpeg"]
    limit = min(pair[role]["peak"]["score"] for role in ("selected", "trial"))

    def hit(rows):
        row = next(r for r in rows if r.get("hud") and r["hud"]["score"] >= limit)
        return dict(frame=row["frame"], seconds=row["seconds"], score=row["hud"]["score"],
                    jpeg=row["image_sha256"])

    a, b = hit(left), hit(right)
    history = score_history(left, right)
    for name in ("selected", "trial"):
        assert history["before_second"][240][name] == pair[name]["peak"]["score"]
    return dict(pair, scores=history, steps=steps, confirmed=sum(s["confirmed"] for s in steps),
                tied=sum(s["route"]["tied_cases"] > 0 for s in steps),
                pickups=sum(s["confirmed"] and s["pickup"] for s in steps),
                common_score=dict(target=limit, selected=a, trial=b,
                                  seconds_ahead=(a["frame"] - b["frame"]) / 20),
                progress=compare_progress(left, right, steps))


def check_proposals(case, board, cache, index):
    """Compare every planned pair with the original audit, including keys held back."""
    label = f"ubuntu-{case}-trial"
    path = restore_member(index["pairs"][label]["practice-records.tar.gz"], index, cache)
    with tarfile.open(path) as archive:
        proposals = json.load(archive.extractfile("trial/pairs.json"))
        rows = turns(archive, "trial")
    issued = {step["issued"]: step for step in board["steps"]}
    withheld = []
    for pair in proposals:
        i = pair["start"] // 4 - 1
        first, following = rows[i:i+2]
        assert first["frame"] == pair["start"] and first["key"] == pair["first"]
        assert witnessed(first, following)
        if "sent" in pair:
            assert following["frame"] == pair["sent"]
            step = issued.pop(pair["sent"])
            assert step["second"] == pair["second"] and step["middle"] == pair["middle"]
            assert step["end"] == pair["end"] and step["flower"] == pair["flower"]
            continue
        assert pair["outcome"] == "abandoned" and following["tool"] == "skip"
        before, after = first["maze_tiles"], following["maze_tiles"]
        assert before != after and following["frame"] == pair["closed"]
        changes = [i for i, (a, b) in enumerate(zip(before, after, strict=True)) if a != b]
        route = check_route(before, pair["player"], pair["middle"], pair["end"], pair["flower"])
        withheld.append(dict(frame=pair["closed"], key=pair["second"], changed_tiles=changes,
                             route=route, before=first["image_sha256"], after=following["image_sha256"]))
    assert not issued
    return withheld


def check_installations(plan, index):
    """Match each first attempt to its original installation receipt and verified archive."""
    jobs = index["installations"]
    assert index["attempts"] == 1 and len(jobs) == len(index["pairs"]) == 8
    assert len({entry["job"] for entry in jobs.values()}) == 8
    for role in ("parent", "trial"):
        package = read(HERE / plan[role + "_package"])
        assert len(set(package["native_helpers"])) == 7
        for case in plan["days"]:
            key = f"ubuntu-{case}-{role}"
            job = jobs[key]
            assert job["attempt"] == 1 and job["kit_files"] == 102
            assert job["tests"] == package["installed_tests"]
            if job["conclusion"] == "success":
                sources = ("clock", "records")
            else:
                assert job["conclusion"] == "failure" and job["rechecked"]
                assert job["failure"] == "legacy unique-arrow check"
                sources = ("original",)
            for source in sources:
                assert job[source + "_artifact"] > 0
                assert len(bytes.fromhex(job[source + "_sha256"])) == 32
            pair = index["pairs"][key]
            assert pair["practice-records.tar.gz"] == key + "-practice-records.tar.gz"
            assert pair[role + "-decisions.zst"].startswith(key + "-camera-")


def results(cache, plan, index, replays):
    assert list(plan["days"]) == ["dec11", "dec12", "dec13", "dec14"]
    check_installations(plan, index)
    report = measure_boards(cache, plan, index, replays, HERE, compare)
    coverage = report["coverage"]
    coverage["installations"] = len(index["installations"])
    for case, board in report["boards"].items():
        board["withheld"] = check_proposals(case, board, cache, index)
    boards = report["boards"].values()
    coverage["withheld"] = sum(len(board["withheld"]) for board in boards)
    for key in ("confirmed", "tied", "pickups"):
        coverage[key] = sum(board[key] for board in boards)
    coverage["issued"] = sum(len(board["steps"]) for board in boards)
    report["checks"].update(all_steps=coverage["confirmed"] == coverage["issued"],
                            at_least_one_fork=coverage["tied"] > 0,
                            complete=coverage["replies"] == 9592 and coverage["receipts"] == 9584)
    report["advance"] = all(report["checks"].values())
    return report


if __name__ == "__main__":
    print(json.dumps(run_series(__file__, HERE, observe, results), indent=2))
