"""Check when the selected contest notebook's existing score-strip filter has an empty result."""

from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
HEALTH = HERE.parent
PAIRED = HEALTH / "shorter-sideways-driver"
sys.path[:0] = [str(HEALTH / "refill-reach"), str(HEALTH / "visible-lookahead")]
from reach import CATALOG, load_packets, read
from race_archives import unpack_archive


def can_hold_five_square(crop):
    # A candidate can wrap the packed row boundary, which can only yield an
    # extra candidate. The original reader decides every candidate case.
    assert crop.size == (64, 26)
    bits = int.from_bytes(crop.convert("1", dither=0).tobytes(), "big")
    horizontal = bits & (bits >> 1) & (bits >> 2) & (bits >> 3) & (bits >> 4)
    return bool(
        horizontal
        & (horizontal >> 64)
        & (horizontal >> 128)
        & (horizontal >> 192)
        & (horizontal >> 256)
    )


def replay(race, agent):
    events = {"replies": 0, "nonempty_strips": 0, "excluded_solid_refill": 0}
    original = agent.race_pickups_under_score

    def compare(blue):
        result = original(blue)
        strip = (10, 8, 64, 24)
        if blue.crop(strip).getbbox() is not None:
            events["nonempty_strips"] += 1
            if not can_hold_five_square(blue.crop((5, 3, 69, 29))):
                events["excluded_solid_refill"] += 1
                assert result.crop(strip).getbbox() is None
        return result

    turns = {
        r["frame"]: [r["tool"], r["params"]]
        for l in (race / "turns.jsonl").read_bytes().splitlines()
        for r in [json.loads(l)]
    }
    driver, catalog = agent.Agent(), None
    with patch.object(agent, "race_pickups_under_score", compare):
        for row, restore in load_packets(race):
            catalog = row.get(CATALOG, catalog)
            obs = restore()
            a = driver.step(obs, catalog)
            assert turns[obs.frame] == [a.tool, a.params]
            events["replies"] += 1
    assert events["replies"] == 599
    return events


def measure(assets, player, kit, scratch):
    sys.path[:0] = [str(player), str(kit)]
    import agent

    pin = read(PAIRED / "builds.json")["release"]
    assert sha256(Path(agent.__file__).read_bytes()).hexdigest() == pin["agent"]
    manifest = read(PAIRED / "archives.json")["groups"]
    counts = {}
    for road, row in read(PAIRED / "results.json")["roads"].items():
        assert row["complete"]
        archive = manifest[row["selected"]][road]
        with TemporaryDirectory(dir=scratch) as tmp:
            directory = Path(tmp) / road
            unpack_archive(archive, assets / archive["asset"], directory)
            race = directory / (road + "-release")
            assert read(race / "practice.json")["notebook_sha256"] == pin["notebook"]
            counts[road] = {"seed": row["seed"], **replay(race, agent)}
    return counts


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    for n in ("earlier_paired_assets", "selected_player", "kit", "scratch"):
        p.add_argument(n, type=Path)
    p.add_argument("--write", action="store_true")
    a = p.parse_args()
    counts = measure(
        *(
            getattr(a, k).resolve()
            for k in ("earlier_paired_assets", "selected_player", "kit", "scratch")
        )
    )
    dest = HERE / "score-strip-eligibility.json"
    if a.write:
        dest.write_text(json.dumps(counts, indent=2) + "\n")
    else:
        assert counts == read(dest)
    print(
        {
            k: sum(r[k] for r in counts.values())
            for k in ("replies", "nonempty_strips", "excluded_solid_refill")
        }
    )
