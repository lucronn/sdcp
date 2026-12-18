"""Verify fresh practice receipts, earlier action sequences and original event pictures."""
from hashlib import sha256
import gzip
import json

from archive import HERE, PRIOR, read_gzip

NOTEBOOK = "c0e60bc61da8019c0439771dec8b14a345e7a92316f065451f841488afed65e8"
SOURCE = "000fffb216b53ae30e6ee744e64a93cb367ab11382784b2d0c56251425a9d45d"


def check_game(host, earlier_game):
    folder = HERE / host
    manifest = json.loads((folder / "practice.json").read_text())
    record = manifest["practice"]
    data = gzip.decompress((folder / "turns.jsonl.gz").read_bytes())
    assert sha256(data).hexdigest() == manifest["journal_sha256"]
    rows = [json.loads(line) for line in data.splitlines()]
    assert record["game"] == "cavebots" and record["notebook_sha256"] == NOTEBOOK and record["source_sha256"] == SOURCE
    assert record["wall_capped_s"] is None and not any(record[key] for key in ("agent_errors", "refused", "dropped"))
    by_frame = {r["frame"]: r for r in rows}
    assert len(rows) == record["steps"] == len(by_frame)
    assert (record["game_s"], len(rows)) == ((600, 2999) if host == "mac" else (60, 299))
    assert list(by_frame) == list(range(4, rows[-1]["frame"] + 1, 4))
    assert manifest["observer_sha256"]["cave_practice_digits.py"] == sha256((HERE / "cave_practice_digits.py").read_bytes()).hexdigest()
    for name, expected in manifest["exhibits"].items():
        assert sha256((folder / name).read_bytes()).hexdigest() == expected
    confirmed = {}
    builds = []
    for row in rows:
        outcome = row.get("dig_outcome", {})
        if outcome.get("outcome") == "excavated":
            click = outcome["click_frame"]
            first, changed, confirmed_frame = outcome["pictures"]
            assert click == first["frame"] < outcome["applied_frame"] <= changed["frame"]
            assert confirmed_frame["frame"] == changed["frame"] + 4
            assert min(changed["stone"], confirmed_frame["stone"]) > first["stone"]
            assert all(by_frame[p["frame"]]["image_sha256"] == p["sha256"] for p in outcome["pictures"])
            assert by_frame[click]["tool"] == "click"
            verify_chain(by_frame, click, confirmed_frame["frame"])
            confirmed[click] = outcome
        if "cave_build_spend" in row:
            build = row["cave_build_spend"]
            start = by_frame[build["frame"]]
            assert start["tool"] == "press_key" and start["params"] == {"key": "q"}
            assert row["frame"] == build["observed_frame"] and build["stone"] - build["cost"] == build["stone_after"]
            verify_chain(by_frame, build["frame"], row["frame"])
            builds.append(build)
    assert len(confirmed) == record["cave_digs"]["excavated"]
    assert builds == record["cave_builds"]["verified"]
    assert confirmed and builds
    assert list(confirmed.values())[-1]["image"] in manifest["exhibits"]
    last_build = builds[-1]
    assert manifest["exhibits"][last_build["image"]] == by_frame[last_build["observed_frame"]]["image_sha256"]
    reproduced = {}
    if host == "mac":
        corrected = [3816, 4428, 7548, 8256, 10356]
        assert all(confirmed[f]["image"] in manifest["exhibits"] for f in corrected)
        smelter, = [b for b in builds if b["frame"] == 3952]
        assert (smelter["stone"], smelter["stone_after"], smelter["observed_frame"]) == (18, 13, 3960)
        assert manifest["exhibits"][smelter["image"]] == by_frame[3960]["image_sha256"]
        assert record["seed"] == earlier_game["practice"]["seed"]
        reproduced = dict(recovered_clicks=corrected, recovered_smelter_frame=3960)
    aligned = [(by_frame[prior["frame"]], prior) for prior in earlier_game["turns"]]
    same_moves = sum((a["tool"], a["params"]) == (b["tool"], b["params"]) for a,b in aligned)
    same_images = sum(a["image_sha256"] == b["image_sha256"] for a,b in aligned)
    assert same_moves == same_images == len(aligned)
    elapsed = record["cave_survival"]["best_battle_hud_interval"]["duration_s"]
    return dict(turns=len(rows), digs=len(confirmed), buildings=len(builds), pictured_battle_s=elapsed,
                comparison_turns=len(aligned), identical_moves=same_moves, identical_pictures=same_images,
                **reproduced)


def verify_chain(rows, start, end):
    for frame in range(start + 4, end + 1, 4):
        before, now = rows[frame - 4], rows[frame]
        receipt = now["previous"]
        assert now["grid_frames"] == before["grid_frames"] == 4 and now["seconds"] > before["seconds"]
        assert now["cave_scene"] == before["cave_scene"] == "battle"
        assert receipt["ok"] is True and receipt["frame"] == frame and receipt["tool"] == before["tool"]
        assert not any(receipt.get(k) for k in ("error", "dropped", "replaced", "notice"))
        assert frame - 4 < receipt["run_frame"] <= receipt["received_frame"] <= frame
        if frame > start + 4:
            assert before["tool"] == "skip"


def check():
    mac = read_gzip(PRIOR / "ten-minutes/trial/run.json.gz")["episodes"][0]
    linux = next(game for game in read_gzip(PRIOR / "linux/circuit.json.gz")["episodes"]
                 if game["practice"]["game"] == "cavebots")
    outputs = {"mac": check_game("mac", mac), "linux": check_game("linux", linux)}
    assert outputs["mac"]["turns"] == 2999
    assert (outputs["mac"]["digs"], outputs["mac"]["buildings"]) == (46, 10)
    hosts = [json.loads((HERE / host / "practice.json").read_text())["observer_sha256"] for host in outputs]
    assert hosts[0] == hosts[1]
    limited = json.loads((HERE / "linux-wall-limit.json").read_text())
    assert limited["notebook_sha256"] == NOTEBOOK and limited["minutes"] == 3.5
    assert limited["game_s"] == limited["wall_capped_s"] < 60 * limited["minutes"]
    assert limited["steps"] == 618 and limited["rendering"]["wall_s"] == 450
    return outputs


if __name__ == "__main__":
    print(json.dumps(check(), indent=2))
