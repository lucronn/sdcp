import json
import sys
import unittest
from hashlib import sha256
from pathlib import Path

project, official, runtime = (Path(v).resolve() for v in sys.argv[1:4])
expected = sys.argv[4]
sys.path[:0] = [str(runtime), str(project), str(official), str(project / "tests")]
import agent

assert sha256(Path(agent.__file__).read_bytes()).hexdigest() == expected
names = [p.stem for p in sorted((project / "tests").glob("test_cave*.py"))]
suite = unittest.defaultTestLoader.loadTestsFromNames(names)
result = unittest.TextTestRunner(stream=sys.stderr).run(suite)
print(
    json.dumps(
        {
            "source": expected,
            "modules": names,
            "tests": result.testsRun,
            "errors": len(result.errors),
            "failures": len(result.failures),
            "skipped": len(result.skipped),
        }
    )
)
raise SystemExit(0 if result.wasSuccessful() and not result.skipped else 1)
