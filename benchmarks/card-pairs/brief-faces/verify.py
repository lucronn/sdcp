"""Read the four original games, score the pictured matches, and check the public circuit."""
import argparse
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import runpy
import sys
import tarfile
from tempfile import TemporaryDirectory

import polars as pl

GAMES = ("parent-known", "trial-known", "parent-fresh", "trial-fresh")
RECORDS = ("turns.jsonl", "pictures.json", "practice.json", "gga_run_details.json", "submission.parquet")
DIAGNOSTIC = "benchmarks/card-pairs/color-borders/live/fresh-card-inputs.tar.gz"


def read(path):
    return json.loads(path.read_bytes())


def write(path, value):
    path.write_text(json.dumps(value, indent=2)+"\n")


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def base_for(name, study, repo):
    if name.endswith("-known"):
        return repo/DIAGNOSTIC
    if name == "trial-fresh":
        return study/"parent-fresh/capture.tar.gz"
    return None


def reassemble(folder, base, target):
    receipt = read(folder/"gateway.json")
    capture = folder/"capture.tar.gz"
    assert digest(capture) == receipt["archive_sha256"]
    assert (digest(base) if base else None) == receipt["base_sha256"]
    with tarfile.open(capture) as archive:
        records = {n: archive.extractfile(n).read() for n in RECORDS}
    packets = json.loads(records["pictures.json"])
    needed = {key for p in packets for _, key in p["recent"]} | {p["image"] for p in packets}
    assert len(needed) == receipt["distinct_jpegs"]
    pictures = {}
    for source in [capture] + ([base] if base else []):
        with tarfile.open(source) as archive:
            for member in archive:
                if not member.isfile() or not member.name.startswith("pictures/"):
                    continue
                key = Path(member.name).stem
                if key in needed and key not in pictures:
                    jpeg = archive.extractfile(member).read()
                    assert sha256(jpeg).hexdigest() == key
                    pictures[key] = jpeg
        if source == capture:
            assert len(pictures) == receipt["included_jpegs"]
    assert pictures.keys() == needed
    with tarfile.open(target, "w") as full:
        for key, value in [(n,v) for n,v in records.items()] + [("pictures/"+k+".jpg",v) for k,v in pictures.items()]:
            info = tarfile.TarInfo(key)
            info.size = len(value)
            full.addfile(info, BytesIO(value))
    return records, packets


def verify(study, repo, *, make=False):
    old_study = repo/"benchmarks/card-pairs/color-borders"
    score_api = runpy.run_path(str(repo/"benchmarks/card-pairs/picture-reuse/align_faces.py"))
    render = runpy.run_path(str(old_study/"game_film.py"))["render"]
    check_film = runpy.run_path(str(old_study/"check_game_film.py"))["verify"]
    sys.path.insert(0, str(repo/"benchmarks/practice-score-references/flower-retries"))
    from regular import circuit
    from score import compare
    identity = read(study/"identity.json")
    assert read(repo/"benchmarks/maze-last-return/selection.json")["after"] == identity["parent"]
    games, rows, packets_by_game = {}, {}, {}
    for name in GAMES:
        folder = study/name
        role, board = name.split("-")
        known = board == "known"
        with TemporaryDirectory() as temp:
            work = Path(temp)
            full = work/"fresh-card-inputs.tar.gz"
            records, packets = reassemble(folder, base_for(name, study, repo), full)
            turns = [json.loads(row) for row in records["turns.jsonl"].splitlines()]
            rows[name], packets_by_game[name] = turns, packets
            practice = json.loads(records["practice.json"])
            detail, = json.loads(records["gga_run_details.json"])["per_game_results"]
            saved, = pl.read_parquet(BytesIO(records["submission.parquet"])).to_dicts()
            assert saved == practice["gateway_row"] and detail["normalized_score"] == saved["score"]
            assert detail["seed"] == practice["seed"] and practice["notebook_sha256"] == identity["parent" if role=="parent" else "candidate"]
            assert (practice["practice_date"], practice["practice_seed_salt"]) == (
                ("2026-11-27", "card-edges-nov27") if known else ("2026-12-02", "cards-two-pictures-dec02"))
            assert (packets[0]["info"]["width"], packets[0]["info"]["height"]) == (840,700)
            assert all((p["image"],p["frame"]) == (t["image_sha256"],t["frame"]) for p,t in zip(packets,turns,strict=True))
            assert len(turns) == practice["steps"] == detail["cadence_stats"]["replies"]
            pairs = score_api["score"](full, None, True, True, icons=score_api["aligned_icons"])
            if make:
                write(folder/"pairs.json",pairs)
                film = render(full, folder/"replay.mp4")
                write(folder/"film.json",film)
            else:
                assert pairs == read(folder/"pairs.json")
            for dest, src in (("game-film.json","film.json"),("fresh-shuffle.mp4","replay.mp4"),("pictured-pairs.json","pairs.json")):
                (work/dest).symlink_to((folder/src).resolve())
            check_film(work)
            clock = ([t["frame"] for t in turns] == list(range(4,1200,4))
                     and practice["game_s"] == detail["elapsed_s"] == 60
                     and not any(practice[k] for k in ("refused","dropped","agent_errors","wall_capped_s")))
            games[name] = dict(seed=practice["seed"], turns=len(turns), full_clock=clock,
                               pairs=pairs["pictured_pairs"], times=[m["seconds"] for m in pairs["matches"]],
                               raw_score=detail["score"], score_file=saved)
    comparisons = {}
    for board in ("known","fresh"):
        a,b = ("parent-"+board,"trial-"+board)
        assert games[a]["seed"] == games[b]["seed"]
        match = compare(rows[a],rows[b])
        count = match["first_different_control"]//4 if match["first_different_control"] else len(rows[a])
        prefix = list(zip(packets_by_game[a][:count],packets_by_game[b][:count],strict=True))
        match["turns_through_first_control_change"] = count
        match["matching_decision_pictures_through_change"] = sum(x["image"]==y["image"] for x,y in prefix)
        match["matching_whole_packets_through_change"] = sum(
            (x["image"],x["recent"]) == (y["image"],y["recent"]) for x,y in prefix)
        comparisons[board] = match
    assert games["parent-known"]["seed"] != games["parent-fresh"]["seed"]
    prior = circuit(repo/"benchmarks/maze-last-return/regular.tar.xz", identity["parent"])
    current = circuit(study/"regular.tar.xz", identity["candidate"])
    regular = {}
    for game, (old,score,host,seed) in prior.items():
        recent,displayed,written,new_seed = current[game]
        assert seed == new_seed
        regular[game] = dict(**compare(old,recent), same_score=score==displayed, same_gateway=host==written)
    archives = read(study/"archives.json")
    replays = read(study/"live-replays.json")
    replayed = all(replays[name][name.split("-")[0]] == {"matching_prefix":games[name]["turns"],"first_change":None}
                   for name in GAMES)
    gates = dict(original_parent=games["parent-known"]["pairs"]==2,
                 known=games["trial-known"]["pairs"]==5,
                 fresh=games["trial-fresh"]["pairs"]==5 and games["trial-fresh"]["pairs"]>=games["parent-fresh"]["pairs"],
                 clocks=all(v["full_clock"] for v in games.values()),
                 original_controls_replayed=replayed,
                 public_games=all(v["matching_prefix"]==149 and v["same_score"] and v["same_gateway"] for v in regular.values()),
                 prior_decks=all(v["parent"]["matching_prefix"]==v["trial"]["matching_prefix"]==v["decisions"]
                                 for k,v in archives.items() if k!="november"))
    return dict(games=games, comparisons=comparisons, regular=regular, gates=gates, qualified=all(gates.values()))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("study",type=Path)
    cli.add_argument("repo",type=Path)
    cli.add_argument("--make",action="store_true",help="write first-run scorecards and encode the original game movies")
    args=cli.parse_args()
    result=verify(args.study.resolve(),args.repo.resolve(),make=args.make)
    if args.make:
        write(args.study/"results.json",result)
    else:
        assert result == read(args.study/"results.json")
    print(json.dumps(result["gates"],indent=2))
