"""Run the earlier flower tests against the same materialized native contestant."""
from hashlib import sha256
import importlib.util
import json
from pathlib import Path
import platform
import sys
import unittest

from same_suite import PassedTests


def run(built, kit, test_file):
    receipt = json.loads((built / "result.json").read_bytes())
    project = built / "candidate-project"
    sys.path[:0] = [str(project), str(kit)]
    import agent
    assert Path(agent.__file__).resolve() == project / "agent.py"
    assert sha256((project / "agent.py").read_bytes()).hexdigest() == receipt["agent"]
    test_spec = importlib.util.spec_from_file_location("test_nearby_flower", test_file)
    module = importlib.util.module_from_spec(test_spec)
    test_spec.loader.exec_module(module)
    suite = unittest.defaultTestLoader.loadTestsFromModule(module)
    result = unittest.TextTestRunner(resultclass=PassedTests).run(suite)
    assert result.wasSuccessful() and len(result.successes) == result.testsRun
    return dict(system=platform.system(), arch=platform.machine(), agent=receipt["agent"],
                notebook=receipt["notebook"], source_sha256=sha256(test_file.read_bytes()).hexdigest(),
                passed=sorted(result.successes))


if __name__ == "__main__":
    print(json.dumps(run(*(Path(x).resolve() for x in sys.argv[1:])), indent=2))
