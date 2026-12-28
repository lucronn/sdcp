"""Run the published issue 361 layouts on the same seed and the two adjacent players."""
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
from hashlib import sha256
import sys


if __name__ == "__main__":
    if len(sys.argv) != 6:
        raise SystemExit("recheck.py PARENT TRIAL KIT BENCHMARKS OUTPUT")
    path = Path(sys.argv[4]) / "pointer-openings/transfer.py"
    assert sha256(path.read_bytes()).hexdigest() == "7a6cfb17b8c26248dcc756df05ca16497cfde3c9ac9b1f06a46de843776da512"
    spec = spec_from_file_location("opening_cases", path)
    suite = module_from_spec(spec)
    spec.loader.exec_module(suite)
    suite.PARENT = "387110f64ef7132929f61b52efeacd7604affcaa49d54579e28fd2eec8c18188"
    sys.argv.extend(["--seed", "252661220261563"])
    suite.main()
