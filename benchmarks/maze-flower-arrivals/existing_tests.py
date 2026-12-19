"""Exercise the existing maze and dungeon regression suites with the frozen participant imported."""
from hashlib import sha256
from pathlib import Path
import json
import sys
import unittest

runtime, project, official, ids = map(lambda s:Path(s).resolve(), sys.argv[1:])
sys.path[:0]=[str(runtime),str(project),str(official)]
import agent
assert Path(agent.__file__).resolve()==runtime/"agent.py"
assert sha256(Path(agent.__file__).read_bytes()).hexdigest()==json.loads(ids.read_bytes())["candidate_agent"]
suite=unittest.TestSuite()
for pattern in ("test_dungeon*.py","test_maze*.py"):
    suite.addTests(unittest.defaultTestLoader.discover(str(project/"tests"), pattern=pattern))
result=unittest.TextTestRunner().run(suite)
if not result.wasSuccessful():raise SystemExit(1)
