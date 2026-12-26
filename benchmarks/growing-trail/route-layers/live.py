"""Run both frozen notebooks against the same fresh food sequence through the organizer."""
import argparse
import json
from pathlib import Path
import sys

from benchmark import HERE, TRAIL, read, save
sys.path.insert(0, str(TRAIL / "documented-turns"))
from play import FIELD, LAYOUTS, SEEDS, play
from measure import original_files, score_game, matching

SALT = "trail-route-layers-2026-12-26"
PINS = {"previous": HERE/"release.json", "candidate": HERE/"candidate.json"}


def run(out, kit, previous, candidate, asset, *, pins=PINS, salt=SALT):
    out.mkdir(parents=True)
    (out/"evidence").mkdir()
    pkgs = {"previous": previous, "candidate": candidate}
    for layout, roles in (("arrows", ("previous", "candidate")), ("sentences", ("candidate", "previous"))):
        for role in roles:
            play(out, kit, pkgs[role], role, "tall", layout, asset, release=pins[role], seed_salt=salt)


def score(folder, output, *, pins=PINS, salt=SALT):
    results = {}
    for layout in ("arrows", "sentences"):
        traces = []
        reports = {}
        for role in ("previous", "candidate"):
            files = original_files(folder/f"tall-{layout}-{role}.tar.gz")
            practice = json.loads(files["practice.json"])
            assert practice["practice_seed_salt"] == salt
            day, size = SEEDS["tall"]
            description = read(TRAIL/"protocol.json")["description"]
            game = score_game(files, read(pins[role])["notebook"], FIELD, size, day, 30,
                              description, LAYOUTS[layout][1], False)
            native, = json.loads(files["gga_run_details.json"])["per_game_results"]
            assert not native["action_errors"] and not native["dropped"]
            rows = [json.loads(line) for line in files["turns.jsonl"].splitlines()]
            frames = {round(t*20):key for p in json.loads(files["pictures.json"]) for t,key in p["recent"]}
            traces.append(({r["frame"]:[r["tool"],r["params"]] for r in rows}, frames, game["events"]))
            reports[role] = {k:game[k] for k in ("notebook","seed","scheduled","turns","pictures","opening","pickups",
                                                   "maximum_body","pictured_resets","actions","gateway_round_trip_ms","events")}
        old, new = traces
        actions = matching(old[0], new[0])
        pictures = matching(old[1], new[1])
        paired = (actions["matching"] == actions["total"] == 149 and pictures["matching"] == pictures["total"] == 596
                  and old[2] == new[2] and reports["previous"]["seed"] == reports["candidate"]["seed"])
        results[layout] = dict(players=reports, actions=actions, pictures=pictures, passed=paired)
    save(output, results)
    print({k:(v["passed"],v["players"]["candidate"]["pickups"]) for k,v in results.items()})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="mode", required=True)
    for name, fields in (("run", ("out","kit","previous","candidate","asset")), ("score", ("folder","output"))):
        cmd = sub.add_parser(name)
        for field in fields:
            cmd.add_argument(field, type=lambda s:Path(s).resolve())
    args = vars(parser.parse_args())
    globals()[args.pop("mode")](**args)
