"""Check the published timing tables and reproduce fresh scores from the downloaded archives."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from statistics import median
from tempfile import TemporaryDirectory
import tarfile

from score_fresh import HERE, read, score


def timings():
    for mode in ("easy","hard"):
        reference = None
        for host in ("mac","ubuntu"):
            result = read(HERE/f"cpu-{host}-{mode}.json")
            totals = {}
            for role, runs in result["runs"].items():
                assert len(runs)==7
                for run in runs:
                    assert len(run["per_turn_ns"])==599 and min(run["per_turn_ns"])>0
                    assert run["total_cpu_ms"]==sum(run["per_turn_ns"])/1e6
                totals[role] = median(r["total_cpu_ms"] for r in runs)
            assert totals==result["median_callback_total_ms"]
            reduction = 100*(1-totals["trial"]/totals["previous"])
            assert reduction == result["percent_less"]
            before,after = (result["trace"][r] for r in ("previous","trial"))
            assert before["frames"]==after["frames"]==2396 and before["decisions"]==after["decisions"]==599
            assert before["sample_count"]==after["sample_count"] and before["sample_trace"]==after["sample_trace"]
            assert after["band_reads"]>0 and after["thumbnail_calls"] < before["thumbnail_calls"]
            current = (before["sample_trace"],after["band_sizes"],after["band_reads"],after["decoded_band_rows"])
            assert reference is None or reference==current
            reference=current
            print(host,mode,f"{reduction:.1f}% less callback CPU",flush=True)


def archives(folder):
    inventory = read(HERE/"archives.json")
    for name,meta in inventory.items():
        file=folder/name
        assert file.stat().st_size==meta["bytes"] and sha256(file.read_bytes()).hexdigest()==meta["sha256"]
    with TemporaryDirectory() as directory:
        for host in ("mac","ubuntu"):
            root = Path(directory)/host
            for mode in ("easy","hard"):
                with tarfile.open(folder/f"{host}-april-{mode}.tar.xz") as tar:
                    tar.extractall(root,filter="data")
            assert json.loads(json.dumps(score(root)))==read(HERE/f"fresh-{host}.json")
            print(host,"camera and input scores reproduced",flush=True)
        path=folder/"mac-standard.tar.xz"
        with tarfile.open(path) as tar:
            tar.extractall(directory,filter="data")
        import sys
        sys.path.insert(0,str(HERE.parents[1]/"crate-pushing/goal-check"))
        from roster import read_circuit,compare_circuits
        pins=read(HERE/"builds.json")
        circuits=[read_circuit(Path(directory)/"standard"/role,pins[role]["notebook"]) for role in ("previous","trial")]
        assert compare_circuits(*circuits)==read(HERE/"standard-mac.json")
        print("Mac standard circuit reproduced",flush=True)


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    cli.add_argument("--archives",type=Path)
    args=cli.parse_args()
    timings()
    if args.archives:
        archives(args.archives)
