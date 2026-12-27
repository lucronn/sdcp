"""Compare complete games from the two notebooks, including the first move after each Q."""
import argparse
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
STUDY = HERE.parent
CAVE = STUDY.parent
sys.path[:0] = [str(STUDY), str(CAVE / "first-visible-offer")]
from disputed_game import CASES
from replay import original, replay
from score import CASES as SCORE_CASES, score, turn


def read(path):
    return json.loads(path.read_bytes())


def score_order(game, order, rows, cameras):
    from agent import CAVE_RECIPES, CAVE_SITE, cave_image, cave_printed_generator, cave_tooltip
    from cave_excavation import applied
    from cave_practice import read_scene, cave_number

    frame, point = order["frame"], tuple(order["point"])
    before = original(game, order["before"])
    view = cave_image(before, bands=True)
    assert cave_tooltip(view, point, (8, 34), CAVE_SITE) == "site"
    recipe = cave_tooltip(view, point, (64, 56), CAVE_RECIPES)
    if recipe is None and cave_printed_generator(view, point):
        recipe = "power"
    assert recipe in ("power", "smelter") and (recipe == "smelter") == order["eligible_smelter"]
    cost = (3, 2, 5) if recipe == "smelter" else (0, 1, 6)
    assert all(v >= required for v, required in zip(order["resources"],cost,strict=True))
    pointer = cameras[frame]["held"]["pointer"]
    initial = order["resources"][2]
    change = None
    for n in range(frame+4, min(max(rows),frame+32)+1, 4):
        if n > frame+4 and rows[n-4]["tool"] != "skip":
            break
        if cameras[n]["held"]["pointer"] != pointer:
            break
        assert applied(rows[n]["previous"], "press_key" if n == frame+4 else "skip", n-4, n)
        photo = rows[n]["image_sha256"]
        assert cameras[n]["image"] == photo
        scene, _, hud = read_scene(original(game, photo))
        balance = cave_number(hud, 749) if scene == "battle" else None
        if balance is not None and balance != initial:
            change = {"frame":n, "balance":balance, "photo":photo}
            break
    next_move = next((r for f,r in rows.items() if f>frame and r["tool"]!="skip"),None)
    return {"frame":frame, "point":list(point), "before":order["before"], "recipe":recipe,
            "stone":initial,"price":cost[2],"first_changed_balance":change,
            "exact_payment":change is not None and change["balance"] == initial - cost[2],
            "delivered":order["delivered_frame"],"first_heading":order["first_camera"],
            "heading_decision":order["first_decision"], "next_move":None if next_move is None else
            {"frame":next_move["frame"], "action":turn(next_move), "photo":next_move["image_sha256"]}}


def one(game, pin, case, reference):
    from heading import SmelterHeading
    day, salt, minutes = CASES[case]
    seconds = round(60 * minutes)
    SCORE_CASES[case] = (str(day),salt,seconds)
    records, legacy = score(game, pin, case)
    rows = {r["frame"]: r for r in records}
    photos = {r["frame"]:r for r in read(game/"pictures.json")}
    assert rows.keys() == photos.keys()
    reader = SmelterHeading(reference.read_bytes())
    readings = replay(game, reader, seconds=seconds)
    orders = [score_order(game,o,rows,photos) for o in readings]
    assert len(orders) == read(game/"practice.json")["cave_builds"]["q_presses"]
    card = {k:legacy[k] for k in ("notebook","seed","decisions","verified_prior_actions",
                                  "excavated","battle_s","official","raw")}
    card.update(orders=orders, exact_debit_buildings=sum(p["exact_payment"] for p in orders))
    return records,card


def compare(games, case, ref):
    pins = read(HERE/"package.json")
    a, parent = one(games/"parent",pins["parent"],case,ref)
    b, trial = one(games/"trial",pins["notebook"],case,ref)
    assert parent["seed"]==trial["seed"]
    zipped = list(zip(a,b,strict=True))
    diff = next(((x,y) for x,y in zipped if turn(x)!=turn(y)),None)
    picture = next((x["frame"] for x,y in zipped if x["image_sha256"]!=y["image_sha256"]),None)
    delta = None if diff is None else {
        "frame":diff[0]["frame"],"parent":turn(diff[0]),"trial":turn(diff[1]),
        "same_picture":diff[0]["image_sha256"]==diff[1]["image_sha256"],
        "photos":[x["image_sha256"] for x in diff]}
    shared = picture is None or (diff is not None and picture>delta["frame"])
    suspects = [o for o in parent["orders"] if o["recipe"]=="smelter" and o["first_heading"] and not o["exact_payment"]]
    results = []
    for o in suspects:
        matched = next((v for v in trial["orders"] if (o["frame"],o["point"],o["before"])
                        ==(v["frame"],v["point"],v["before"])),None)
        seconds = None
        if matched and matched["first_heading"] and o["next_move"] and matched["next_move"]:
            seconds = (o["next_move"]["frame"] - matched["next_move"]["frame"]) / 20
        qualifies = bool(seconds is not None and seconds>=.4 and shared and delta
                         and matched["heading_decision"] and matched["next_move"]["frame"]==delta["frame"]
                         and matched["heading_decision"]["frame"]<=delta["frame"] and
                         matched["next_move"]["action"]!=["skip",{}] and not matched["exact_payment"])
        results.append({"order_frame":o["frame"], "same_order_picture":matched is not None,
                        "earlier_by_s":seconds, "meets_registered_time_test":qualifies})
    return {"case":case,"parent":parent,"trial":trial,"first_changed_action":delta,
            "first_changed_decision_picture":picture,"same_pictures_through_first_move":shared,
            "different_controls":sum(turn(x)!=turn(y) for x,y in zipped),
            "different_pictures":sum(x["image_sha256"]!=y["image_sha256"] for x,y in zipped),
            "disputed_orders":results}


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("games",type=Path)
    parser.add_argument("source",type=Path,help="Installed full-price notebook source and native helpers")
    parser.add_argument("case",choices=CASES)
    args=parser.parse_args()
    sys.path.insert(0,str(args.source.resolve()))
    print(json.dumps(compare(args.games,args.case,STUDY/"calibration.jpg"),indent=2))
