"""Replay the July 14 practice camera up to the first changed action."""
from argparse import ArgumentParser
from functools import partial
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import sys
from types import SimpleNamespace


PARENT = "67e4b636aee1bf57422f7e35e17c7904d269358ba0a96949fbab467ecefe04f6"


def read(path):
    return json.loads(path.read_bytes())


def load_player(root, kit, benchmarks):
    reader = benchmarks / "submission-output/compact-policy-sources/notebook_imports.py"
    modules = root / "modules"
    book = (root / "sdcp-contest.ipynb").read_bytes()
    files = dict(run_path(str(reader))["python_cells"](json.loads(book)))
    assert set(files) == {p.name for p in modules.glob("*.py")}
    for name, body in files.items():
        assert (modules / name).read_bytes() == body
    sys.path[:0] = [str(modules), str(kit)]
    import agent
    import flap_flight
    for policy in (agent, flap_flight):
        assert Path(policy.__file__).resolve().parent == modules
    return sha256(book).hexdigest()


def headings(obs):
    from agent import component_boxes, game_thumbnail
    from flap_flight import flight_end_heading

    return [flight_end_heading(game_thumbnail(jpeg, 480), component_boxes)
            for _, jpeg in obs.frames[-2:]]


def matching_pair(boxes):
    return all(boxes) and max(abs(x - y) for x, y in zip(*boxes)) <= 2


def fixtures(packets):
    """Isolate the evidence checks on archived title, play and scorecard pictures."""
    from agent import component_boxes, game_thumbnail
    from flap_flight import FlapFlight, FlightTitle

    opening, over = packets[488], packets[524]
    title = game_thumbnail(opening.image, 320)
    first, second = (40, 113, 12, 14), (40, 144, 12, 14)
    checked = []

    def sample(source, frame, receipt=None):
        return SimpleNamespace(info=source.info, image=source.image, last_action=receipt,
            frames=[((frame - 1) / 20, source.frames[-2][1]), (frame / 20, source.image)])

    def depart(case):
        player = FlapFlight("Space", opening.info["controls"].lower(), ("Space", True))
        marker = FlightTitle.capture(opening, 488, 20, title, game_thumbnail)
        player.title = marker
        receipt = packets[492].last_action
        receipts = {"missing receipt": None, "stale receipt": dict(receipt, run_frame=487),
                    "rejected launch": dict(receipt, ok=False), "other tool": dict(receipt, tool="skip")}
        for f in range(492, 525, 4):
            if (case == "gap in movement" and f == 512) or (case == "gap after movement" and f == 520):
                continue
            obs = sample(packets[f], f, receipts.get(case, receipt) if f == 492 else None)
            small = game_thumbnail(obs.image, 320)
            actor = {512: first, 516: second}.get(f)
            if f == 516:
                actor = {"stationary actor": first, "actor jumps sideways": (91, 144, 12, 14),
                         "different size": (40, 144, 28, 30)}.get(case, actor)
            if actor:
                if case == "overlay without actor":
                    actor = None
                if case in ("persistent title", "compact change"):
                    small = title.copy()
                    if case == "compact change":
                        small.paste("black", (151, 87, 164, 102))
            if f == 520 and case == "resized":
                obs.info = dict(obs.info, width=obs.info["width"] + 1)
            assert not marker.returned(obs, f, 4, 20, small, game_thumbnail, (), actor)
        assert marker.features is None
        return player

    def visible(player, frame=524, receipt=None, case=""):
        obs = sample(over, frame, receipt)
        scene = (*second, 177, []) if case == "actor still present" else None
        if case == "transient heading":
            obs.frames[0] = ((frame - 1) / 20, packets[516].image)
        if case == "missing adjacent picture":
            obs.frames = obs.frames[1:]
        return player.scorecard_visible(obs, frame, 4, 20, scene, game_thumbnail, component_boxes)

    for case in ("missing receipt", "stale receipt", "rejected launch", "other tool",
                 "stationary actor", "actor jumps sideways", "different size",
                 "persistent title", "compact change", "overlay without actor",
                 "gap in movement", "gap after movement", "resized",
                 "actor still present", "transient heading", "missing adjacent picture"):
        player = depart(case)
        assert not visible(player, case=case) and player.title.features is None, case
        checked.append(case)

    accepted = dict(tool="press_key", ok=True, run_frame=525)
    for case, receipt in (("no retry receipt", None), ("stale retry receipt", dict(accepted, run_frame=520)),
                          ("failed retry", dict(accepted, ok=False)), ("accepted retry", accepted)):
        player = depart(case)
        assert player.title.early_features is not None and visible(player)
        assert not visible(player, 528, receipt) and not visible(player, 540)
        assert visible(player, 544) == (case == "accepted retry")
        assert not visible(player, 548, dict(accepted, run_frame=545))
        assert not visible(player, 564)
        checked.append(case)

    player = depart("return")
    assert visible(player)
    marker = player.title
    assert not marker.returned(sample(over, 528, accepted), 528, 4, 20,
                               game_thumbnail(over.image, 320), game_thumbnail, ())
    partial = sample(opening, 532)
    partial.frames[0] = (531 / 20, over.image)
    assert not marker.returned(partial, 532, 4, 20, title, game_thumbnail, ())
    assert marker.returned(sample(opening, 536), 536, 4, 20, title, game_thumbnail, ())
    checked.append("receipt followed by one and then two title pictures")
    return checked


def replay(args):
    notebook = load_player(args.player.resolve(), args.kit.resolve(), args.benchmarks)
    from agent import Agent, game_thumbnail
    from gga.protocol import Observation, ToolSpec, validate
    from kaggle_evaluation.core.relay import Client

    camera_turns = run_path(str(args.benchmarks / "unfamiliar-paddle/camera_replay.py"))["camera_turns"]
    folder = args.camera
    practice = read(folder / "practice.json")
    assert practice["steps"] == 299 and practice["seed"] == 1069735682
    assert not any(practice[k] for k in ("agent_errors", "dropped", "refused"))
    source = {name: sha256((folder / name).read_bytes()).hexdigest() for name in
              ("camera-requests.jsonl", "turns.jsonl", "pictures.json", "practice.json")}
    result = dict(notebook=notebook, recording=practice["notebook_sha256"],
                  seed=practice["seed"], evidence=source, trace=[], difference=None)
    parent = read(args.parent) if args.parent else None
    if parent:
        assert parent["notebook"] == PARENT and parent["evidence"] == source
        assert parent["matching_actions"] == 299 and parent["difference"] is None
    else:
        assert notebook == PARENT
    player = Agent()
    previous = None
    matched = skipped = 0
    snapshots = {}
    requests = sha256()
    turns = camera_turns(folder, 299, partial(Client.serialize_request, None))
    for count, (turn, context, packet, tools, _) in enumerate(turns, 1):
        obs = Observation(**packet)
        f = obs.frame
        assert f == count * 4 and obs.elapsed_s == f / 20
        assert [t for t, _ in obs.frames] == [i / 20 for i in range(f - 3, f + 1)]
        assert obs.image == obs.frames[-1][1]
        receipt = obs.last_action
        if previous:
            assert receipt["tool"] == previous and receipt["ok"] is True
            assert f - 4 < receipt["run_frame"] <= f
        previous = turn["tool"]
        requests.update(bytes.fromhex(context["wire_sha256"]))
        action = player.step(obs, [ToolSpec(**item) for item in tools])
        params = validate(action.tool, action.params, obs.info["width"], obs.info["height"])
        same = (action.tool, params) == (turn["tool"], turn["params"])
        if 488 <= f <= 544 or f == 1196:
            snapshots[f] = obs
            flight = player.unfamiliar.flap
            title = flight.title
            edges = title.edges(game_thumbnail(obs.image, 320), title.bounds)
            boxes = headings(obs) if f >= 520 else []
            result["trace"].append(dict(frame=f, seconds=obs.elapsed_s, jpeg=turn["image_sha256"],
                reply=action.tool, params=params, previous_run=receipt["run_frame"],
                accepted=title.accepted, gate_frame=title.gate_frame,
                actor_x=flight.x, actor_y=flight.last_y, height=flight.body_height,
                opening_fraction=round(float(edges[title.ink].mean()), 4),
                provisional=getattr(title, "early_features", None) is not None,
                features=title.features is not None, headings=boxes))
            if f == 524:
                assert matching_pair(boxes)
        if not same:
            assert parent and 524 <= f <= 544 and turn["tool"] == "skip"
            assert action.tool == "press_key" and params == {"key": "Space"}
            assert matching_pair(headings(obs))
            result["difference"] = dict(frame=f, previous=turn["tool"], action=action.tool,
                                        params=params, request=context["wire_sha256"])
            break
        matched += 1
        if f >= 524 and action.tool == "skip":
            skipped += 1
    result.update(verified_requests=count, verified_pictures=4 * count, receipts=count - 1,
                  ordered_requests=requests.hexdigest(), matching_actions=matched)
    if parent:
        assert result["difference"] is not None
        result["fixtures"] = fixtures(snapshots)
    else:
        assert matched == 299 and skipped == 169
        assert matching_pair(result["trace"][-1]["headings"])
        result["skips_from_524"] = skipped
    return result


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for arg in ("player", "kit", "benchmarks", "camera", "output"):
        cli.add_argument(arg, type=Path)
    cli.add_argument("--parent", type=Path, help="Verified predecessor report for trial mode")
    args = cli.parse_args()
    result = replay(args)
    with args.output.open("x") as output:
        json.dump(result, output, indent=2)
        output.write("\n")
    print(result["notebook"], result["matching_actions"], result["difference"])
