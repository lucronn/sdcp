"""Rebuild each organizer request, command and pictured balance from the first two flight pairs."""
from dataclasses import asdict
from hashlib import sha256
from io import BytesIO
import json
import sys
import tarfile
from zlib import crc32

from tracking import EARLIER, HERE, SELECTED, decode, load_agent, read, same_controls, verify_kit

sys.path.insert(0, str(EARLIER))
from audit import GAME, SECONDS, receipts, reserve_transitions
from camera import FILES

ROLES = ("selected", "trial")


def unpack(archive, case):
    """Read shared JPEGs once, following only prior links to the same picture."""
    games = {f"{case}-{role}": ({}, {}) for role in ROLES}
    archive.seek(0)
    with tarfile.open(fileobj=archive, mode="r:gz") as files:
        for item in files:
            arm, _, name = item.name.partition("/")
            if arm not in games:
                raise ValueError(f"Expected course {case}, found {arm}")
            data, photos = games[arm]
            if name in FILES and item.isfile() and name not in data:
                data[name] = files.extractfile(item).read()
                continue
            key = name.removeprefix("pictures/").removesuffix(".jpg")
            if name != f"pictures/{key}.jpg" or key in photos:
                raise ValueError(f"Unexpected archive entry {item.name}")
            if item.islnk() and item.linkname == f"{case}-selected/{name}":
                photos[key] = games[f"{case}-selected"][1][key]
            elif item.isfile():
                jpeg = files.extractfile(item).read()
                if sha256(jpeg).hexdigest() != key:
                    raise ValueError(f"Camera digest differs at {item.name}")
                photos[key] = jpeg
            else:
                raise ValueError(f"Unexpected link at {item.name}")
    return {role: games[f"{case}-{role}"] for role in ROLES}


def replay(data, rows, player):
    from kaggle_evaluation.core.relay import Client

    tools = None
    digest = sha256()
    try:
        for (obs, turn), raw in zip(rows, data["camera-requests.jsonl"].splitlines(), strict=True):
            frame = obs.frame
            if (obs.info["game_id"] != GAME or obs.elapsed_s != turn["seconds"] or
                    turn["seconds"] != frame / 20 or turn["fps"] != 20 or turn["grid_frames"] != 4 or
                    any(t != i / 20 for i, (t, _) in enumerate(obs.frames, frame - 3))):
                raise ValueError(f"Unexpected game or camera clock at frame {frame}")
            context = json.loads(raw)
            tools = context.get("tools", tools)
            request = Client.serialize_request(None, "predict", {"observation": asdict(obs), "tools": tools})
            wire = request.SerializeToString(deterministic=True)
            if len(wire) != context["wire_bytes"] or sha256(wire).hexdigest() != context["wire_sha256"]:
                raise ValueError(f"Organizer request differs at frame {frame}")
            digest.update(bytes.fromhex(context["wire_sha256"]))
            action = player.step(obs, tools)
            if turn.get("agent_error") or (turn["tool"], turn["params"]) != (action.tool, action.params):
                raise ValueError(f"Archived command differs from replay at frame {frame}")
    finally:
        if player.frame_decoder is not None:
            player.frame_decoder.shutdown()
    return digest.hexdigest()


def balances(rows, shots, practice, clean):
    from practice_hud import confirmed_flight_earnings, pictured_panel, read_flight_menu, read_panel

    readings = []
    for obs, turn in rows:
        hud = read_panel(pictured_panel(obs.image)) or read_flight_menu(obs.image)
        for field in ("cash", "ships", "menu", "result_cash", "cash_candidates",
                      "cash_prefix_candidates", "cash_if_uncovered"):
            if hud.get(field) != turn.get(field):
                raise ValueError(f"Pictured {field} differs at frame {obs.frame}")
        readings.append(dict(turn, **hud))
    closing = [(t / 20, shots[t]) for t in (len(shots) - 1, len(shots))] if clean else ()
    money = confirmed_flight_earnings(readings, closing_frames=closing)
    if money != practice["flight_earnings"]:
        raise ValueError("Reconstructed cash differs from the practice receipt")
    best = max((leg["result_cash"] if leg["result_cash"] is not None else leg["confirmed_peak"]
                for leg in money["legs"] if leg["reliable"]), default=None)
    final, losses = reserve_transitions(readings, money)
    return dict(best_cash=best, confirmed_cash=money["confirmed_dollars"], legs=money["legs"],
                confirmed_restarts=money["confirmed_restarts"], final_ships=final, transitions=losses,
                reserve_losses=sum(t["before"] - t["after"] for t in losses))


def verify_game(data, photos, pin, salt, module):
    import polars as pl
    from practice_grid import decision_grid

    practice = json.loads(data["practice.json"])
    details = json.loads(data["gga_run_details.json"])
    game, = details["per_game_results"]
    saved, = pl.read_parquet(BytesIO(data["submission.parquet"])).to_dicts()
    seed = crc32(f"{salt}:{GAME}".encode())
    if not (practice["practice_date"] == "2026-12-22" and practice["practice_seed_salt"] == salt
            and game["seed"] == practice["seed"] == seed and practice["source_sha256"] == pin["agent"]
            and practice["notebook_sha256"] == json.loads(data["notebook/listening.json"])["notebook_sha256"]
            == pin["notebook"]):
        raise ValueError("Unexpected course or participant")
    if not (saved == practice["gateway_row"] and saved["game_id"] == game["game_id"] == practice["game"] == GAME
            and saved["score"] == details["mean_score"] == game["normalized_score"]
            and details["per_game_scores"] == {GAME: saved["score"]} and game["score"] == practice["raw_score"]):
        raise ValueError("Organizer and practice score records disagree")

    try:
        rows, shots = decode(data, photos)
    except (AssertionError, KeyError, ValueError) as exc:
        raise ValueError(f"Camera or following receipt failed validation on {salt}, {pin['notebook']}") from exc
    requests = replay(data, rows, module.Agent())
    turns = [turn for _, turn in rows]
    following = receipts(turns)
    cadence, render = game["cadence_stats"], game["render_stats"]
    drawn = game["picture_stats"]["drawn"]
    clean = (game["status"] == "ok" and render["game_s"] == practice["game_s"] == game["elapsed_s"] == SECONDS
             and drawn == 1700 and len(shots) == 1696 and following == 423 and not turns[0]["previous"]
             and game["steps"] == practice["steps"] == cadence["replies"] == len(rows) == 424
             and practice["decision_grid"] == decision_grid(turns) and not game["action_errors"] and not game["dropped"]
             and not any(cadence[k] for k in ("refused", "skipped", "dropped", "replaced", "relaunches", "reloads"))
             and render["input_timeouts"] == 0 and not render["wall_capped_s"] and not render["hangs"]
             and not any(practice[k] for k in ("wall_capped_s", "agent_errors", "refused", "dropped")))
    result = dict(notebook=pin["notebook"], seed=seed, salt=salt, game_s=game["elapsed_s"],
                  drawn=drawn, camera_frames=len(shots), turns=len(rows), clean_receipts=following,
                  request_digest=requests, replayed_commands=len(rows), input_timeouts=render["input_timeouts"],
                  dropped=game["dropped"], clean_clock=clean, raw_score=game["score"], organizer_row=saved,
                  **balances(rows, shots, practice, clean))
    return result, turns, shots


def compare(case, games):
    from gga.protocol import Action

    old, before, camera = games["selected"]
    new, after, revised = games["trial"]
    picture = next((t for t in camera if camera[t] != revised[t]), None)
    first = None
    commands = None
    pointer_only = False
    for a, b in zip(before, after, strict=True):
        if (a["tool"], a["params"]) != (b["tool"], b["params"]):
            first = a["frame"]
            commands = {role: {"tool": turn["tool"], "params": turn["params"]}
                        for role, turn in zip(ROLES, (a, b))}
            try:
                pointer_only = same_controls(a, Action(b["tool"], b["params"]))
            except (AssertionError, ValueError):
                pointer_only = False
            break
    common = first is not None and (picture is None or picture > first) and old["seed"] == new["seed"]
    valid = all(g["clean_clock"] and g["confirmed_cash"] is not None and g["final_ships"] is not None
                for g in (old, new))
    return dict(case=case, selected=old, trial=new, first_changed_request=first, first_changed_picture=picture,
                first_commands=commands, same_camera_to_first_change=common, pointer_only_at_change=pointer_only,
                comparable=valid and common and pointer_only)


def verify_pair(archive, case, kit, selected, trial):
    if not __debug__:
        raise RuntimeError("The camera verifier requires Python assertions")
    if case not in ("i", "j"):
        raise ValueError("Expected course i or j")
    verify_kit(kit)
    sys.path[:0] = [str(selected), str(kit)]
    pins = {"selected": read(SELECTED / "package.json"), "trial": read(HERE / "package.json")}
    releases = {"selected": read(SELECTED / "selection.json"), "trial": read(HERE / "candidate.json")}
    if (pins["trial"]["parent"] != pins["selected"]["source"] or
            any(pins[r][k] != releases[r][k] for r in ROLES for k in ("source", "notebook"))):
        raise ValueError("Package identities disagree with the registered releases")
    records = unpack(archive, case)
    games = {}
    for role, folder in (("selected", selected), ("trial", trial)):
        module = load_agent(folder, pins[role], f"flight_{role}")
        games[role] = verify_game(*records[role], pins[role], f"cockpit-motion-{case}", module)
    return compare(case, games)


def summarize(pairs):
    if set(pairs) != {"i", "j"} or any(key != pair["case"] for key, pair in pairs.items()):
        raise ValueError("Both registered pairs are required")
    totals = {}
    for role in ROLES:
        games = [p[role] for p in pairs.values()]
        cash = [g["best_cash"] for g in games]
        totals[role] = dict(best_cash=sum(cash) if None not in cash else None,
                            reserve_losses=sum(g["reserve_losses"] for g in games))
    old, new = totals["selected"], totals["trial"]
    checks = dict(comparable=all(p["comparable"] for p in pairs.values()),
                  cash=old["best_cash"] is not None and new["best_cash"] is not None
                  and new["best_cash"] > old["best_cash"] and new["best_cash"] * 100 >= old["best_cash"] * 105,
                  losses=new["reserve_losses"] <= old["reserve_losses"])
    return dict(**totals, checks=checks, passed=all(checks.values()))
