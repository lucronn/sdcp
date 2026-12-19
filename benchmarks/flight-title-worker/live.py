"""Run a frozen parent or trial through the ordinary dated flight notebook entry point."""
import argparse
from datetime import date
from hashlib import sha256
import json
from pathlib import Path
import sys
from types import SimpleNamespace

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("project","official","notebook","output"):
        parser.add_argument(name,type=lambda s:Path(s).resolve())
    parser.add_argument("role",choices=("parent","candidate"))
    args=parser.parse_args()
    identity=json.loads(Path(__file__).with_name("identity.json").read_bytes())
    assert sha256(args.notebook.read_bytes()).hexdigest()==identity[args.role]
    sys.path[:0]=[str(args.project),str(args.official)]
    from practice_notebook import practice
    practice(SimpleNamespace(notebook=args.notebook,output=args.output,games="asteroid_capitalist",
                             minutes=.5,practice_date=date(2026,7,23),hash_frames=True,
                             profile_decisions=True,reuse_tool_catalog=True),args.official)
