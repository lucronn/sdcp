"""Check recorded controls and dig evidence over the two full-length public games."""
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent), str(HERE.parents[1])]
from measure import confirmation_reads, read
from benchmark import installed, verify_maps
from build_read_diagnostic import pictures
from build import PARENT


def worker(role, package, selected, kit, recording):
    sys.path[:0] = [str(package), str(kit)]
    pin = read((PARENT if role == "selected" else HERE)/"package.json")
    assert sha256((package.parent/"sdcp-contest.ipynb").read_bytes()).hexdigest() == pin["notebook"]
    record = read(recording/"practice.json")
    assert record["steps"] == 2999 and record["game_s"] == 600
    player = installed(package, "checked_cave_player")
    reference = installed(selected, "full_cave_reference")
    digs = confirmation_reads(player, reference, pictures(recording))
    boards, _ = verify_maps(player, reference, pictures(recording))
    facts = [{key: row[key] for key in ("frame","point","distance","board","crops")} for row in digs]
    return {"controls":record["steps"], "checks":len(digs), "nearby":sum(r["distance"]<=96 for r in digs),
            "needed_board":sum(r["board"] for r in digs), "decoder_calls":sum(len(r["decodes"]) for r in digs),
            "surveys":len(boards), "board_positions":len(boards)*len(reference.CAVE_BLOCK_CENTERS),
            "boards_sha256":sha256(json.dumps(boards).encode()).hexdigest(),
            "dig_crops_sha256":sha256(json.dumps(facts).encode()).hexdigest()}


def compare(selected, trial, kit, august, november):
    result = {}
    for name, recording in (("august",august),("november",november)):
        pair = {}
        for role, package in (("selected",selected),("trial",trial)):
            args = [sys.executable,__file__,"--worker",role,package,selected,kit,recording]
            pair[role] = json.loads(subprocess.check_output(args))
        assert all(pair["selected"][k] == pair["trial"][k] for k in pair["trial"] if k != "decoder_calls")
        result[name] = pair
    return result


if __name__ == "__main__":
    if sys.argv[1:2] == ["--worker"]:
        result = worker(sys.argv[2], *map(Path, sys.argv[3:]))
    else:
        result = compare(*map(Path, sys.argv[1:]))
    print(json.dumps(result,indent=2))
