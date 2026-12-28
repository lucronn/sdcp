"""Audit low-charge decisions in the four published common-step trial ledgers."""
from argparse import ArgumentParser
import gzip
from hashlib import sha256
from importlib.util import module_from_spec, spec_from_file_location
from io import BytesIO
import json
from pathlib import Path
import tarfile


INDEX = "a488b7947c77250321b051f4d417bcbca84567461cce21a963697212def5df1a"
RESULTS = "e85c9c846f2fab5644b9ff3d56824327564c230ea2be52df7dbb938706652782"
ORACLE = "f8a178d1d71be5eb276ef8cc3df2e65b752cb4021de411b332b3641966541d1d"


def checked(path, digest):
    data = path.read_bytes()
    if sha256(data).hexdigest() != digest:
        raise ValueError(f"Digest mismatch for {path.name}")
    return data


def ledger(path, digest):
    with tarfile.open(fileobj=BytesIO(checked(path, digest)), mode="r:gz") as archive:
        with gzip.GzipFile(fileobj=archive.extractfile("trial/turns.jsonl.gz")) as stream:
            rows = [json.loads(line) for line in stream]
    if [r["frame"] for r in rows] != list(range(4, 4800, 4)) or rows[0]["previous"]:
        raise ValueError(f"Incomplete four-minute ledger in {path.name}")
    for before, now in zip(rows, rows[1:]):
        ack = now["previous"]
        if (ack["ok"] is not True or ack["tool"] != before["tool"] or ack["frame"] != now["frame"]
                or not before["frame"] <= ack["run_frame"] <= ack["received_frame"] < now["frame"]
                or any(ack.get(k) for k in ("error", "notice", "refused", "dropped", "replaced"))):
            raise ValueError(f"Bad receipt in {path.name} at frame {now['frame']}")
    return rows


def board(row):
    return row.get("maze_tiles") or (row.get("maze_scene") or {}).get("cells") or ""


def position(cell):
    return dict(index=cell, column=cell % 30, row=cell // 30)


def reading(row):
    return dict(frame=row["frame"], seconds=row["seconds"], sha256=row["image_sha256"], **row["hud"])


def observed_step(rows, i, player, dest):
    """Require a clean press, an intervening skip and matching visual feedback."""
    if i + 2 >= len(rows):
        return None
    before, wait, after = rows[i:i+3]
    if wait["tool"] != "skip" or wait.get("hud") != before["hud"] or not after.get("hud"):
        return None
    for change in after.get("arrow_feedback", []):
        if (change["status"] == "observed" and change["key"] == before["key"]
                and change["issued_frame"] == before["frame"] and change["applied_frame"] == wait["frame"]
                and change["decision_frame"] == after["frame"]
                and change["before"] == before["hud"] and change["after"] == after["hud"]):
            return dict(before=reading(before), player=position(player), destination=position(dest),
                        action=dict(tool=before["tool"], params=before["params"]), receipt=wait["previous"],
                        first_visible_frame=change["first_new_frame"], after=reading(after))
    return None


def audit(rows, oracle):
    counts = {"pickup_plus_five": 0, "stairs_minus_one": 0}
    examples, matches = {}, []
    for i, row in enumerate(rows):
        cells = board(row)
        hud = row.get("hud")
        if (row["tool"] != "press_key" or not hud or hud["score"] != hud["floor"] * hud["nutrients"]
                or len(cells) != 600 or cells.count("@") != 1 or cells.count(">") != 1):
            continue
        player, stairs = cells.index("@"), cells.index(">")
        neighbors = dict(oracle.neighbors(player))
        dest = neighbors.get(row["params"]["key"])
        if dest is None:
            continue
        charge = hud["battery"]
        if cells[dest] in "b>":
            step = observed_step(rows, i, player, dest)
            if not step:
                continue
            later = step["after"]
            if later["nutrients"] != hud["nutrients"] or later["score"] != later["floor"] * later["nutrients"]:
                continue
            if (cells[dest] == "b" and later["battery"] == charge + 5 and later["floor"] == hud["floor"]
                    and board(rows[i+2]).find("@") == dest):
                kind = "pickup_plus_five"
            elif dest == stairs and later["battery"] == charge - 1 and later["floor"] == hud["floor"] + 1:
                kind = "stairs_minus_one"
            else:
                continue
            counts[kind] += 1
            examples.setdefault(kind, step)
            continue
        if cells[dest] != "." or not 2 <= charge <= 7 or hud["nutrients"] <= hud["floor"]:
            continue
        beside_exit = {cell for _, cell in oracle.neighbors(stairs)}
        batteries = [cell for cell in neighbors.values() if cells[cell] == "b" and cell in beside_exit]
        if len(batteries) != 1:
            continue
        step = observed_step(rows, i, player, dest)
        if not step or board(rows[i+2]).find("@") != dest:
            raise ValueError(f"Unconfirmed empty move at {row['frame']}")
        flowers = [dict(cell=position(cell), recorded_step=oracle.flower_value(cells, dest, cell, stairs),
                        battery_step=oracle.flower_value(cells, batteries[0], cell, stairs))
                   for cell, tile in enumerate(cells) if tile == "f"]
        depleted = next((r for r in rows[i+1:] if (r.get("hud") or {}).get("battery") == 0), None)
        matches.append(dict(**step, battery=position(batteries[0]), stairs=position(stairs),
                            three_turn_flower_estimates=flowers, depletion=reading(depleted) if depleted else None))
    return dict(decisions=len(rows), receipts=len(rows) - 1, matches=matches, confirmed_examples=examples,
                witnessed=counts, peak=reading(max(rows, key=lambda r: (r.get("hud") or {}).get("score", 0))))


def survey(assets, benchmarks):
    study = benchmarks / "maze-reserves/common-step"
    index = json.loads(checked(study / "series-archives.json", INDEX))
    published = json.loads(checked(study / "results.json", RESULTS))["boards"]
    path = benchmarks / "maze-adjacent-batteries/route_oracle.py"
    checked(path, ORACLE)
    spec = spec_from_file_location("route_oracle", path)
    oracle = module_from_spec(spec)
    spec.loader.exec_module(oracle)
    games = {}
    for day in ("dec11", "dec12", "dec13", "dec14"):
        name = index["pairs"][f"ubuntu-{day}-trial"]["practice-records.tar.gz"]
        digest = index["files"][name]["sha256"]
        game = audit(ledger(assets / name, digest), oracle)
        reference = published[day]["trial"]
        if game["peak"] != reference["peak"]:
            raise ValueError(f"Peak differs from publication for {day}")
        games[day] = dict(date=published[day]["date"], notebook=reference["notebook"],
                          archive=name, sha256=digest, **game)
    summary = dict(decisions=sum(g["decisions"] for g in games.values()),
                   receipts=sum(g["receipts"] for g in games.values()),
                   matches=sum(len(g["matches"]) for g in games.values()),
                   pickup_plus_five=sum(g["witnessed"]["pickup_plus_five"] for g in games.values()),
                   stairs_minus_one=sum(g["witnessed"]["stairs_minus_one"] for g in games.values()))
    return dict(summary=summary, games=games, index_sha256=INDEX, results_sha256=RESULTS,
                oracle_sha256=ORACLE, coordinates="Zero-based columns and rows on a 30 by 20 grid",
                model="Three-turn intercept estimate for each pictured flower, discounted by 0.93 per drift")


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    for name in ("assets", "benchmarks", "output"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    report = survey(args.assets, args.benchmarks)
    with args.output.open("x") as out:
        print(json.dumps(report, indent=2), file=out)
    print(json.dumps(report["summary"]))
