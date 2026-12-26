"""Name retained records by board and share any pair of byte-identical camera streams."""
import argparse
from hashlib import file_digest
import json
from pathlib import Path

def prepare(pair, case, output):
    pins=json.loads((pair/"archives.json").read_bytes())
    output.mkdir(parents=True)
    sources={}
    files={}
    for name,meta in sorted(pins.items()):
        raw=pair/name
        with raw.open("rb") as f:
            if meta["bytes"]!=raw.stat().st_size or meta["sha256"]!=file_digest(f,"sha256").hexdigest():
                raise ValueError(f"Unexpected archive {name}")
        public=(f"{case}-camera-{meta['sha256'][:16]}.zst" if name.endswith(".zst")
                else f"{case}-{name}")
        if public not in files:
            (output/public).hardlink_to(raw)
            files[public]=meta
        sources[name]=public
    manifest=dict(sources=sources,files=files)
    (output/(case+"-archives.json")).write_text(json.dumps(manifest,indent=2)+"\n")
    return manifest

if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("pair",type=Path)
    cli.add_argument("case")
    cli.add_argument("output",type=Path)
    a=cli.parse_args()
    prepare(a.pair,a.case,a.output)
