"""Rebuild ordinary Mac dylibs with their previous install names for an exact-file comparison."""

import json
import os
from pathlib import Path
import sys


def main():
    args = sys.argv[1:]
    if "-shared" in args and "-o" in args:
        name = Path(args[args.index("-o") + 1]).name
        ids = json.loads(Path(os.environ["SDCP_CONTROL_INSTALL_NAMES"]).read_bytes())
        if name in ids:
            args.extend(["-Xlinker", "-install_name", "-Xlinker", ids[name]])
    os.execv("/usr/bin/cc", ["cc", *args])


if __name__ == "__main__":
    main()
