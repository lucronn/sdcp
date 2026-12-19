"""Run existing printed-maze and rescue suites against the actual staged contestant."""
from hashlib import sha256
import json
from pathlib import Path
import sys
import unittest

runtime,official,project=map(Path,sys.argv[1:])
ids=json.loads(Path(__file__).with_name("identity.json").read_bytes())
sys.path[:0]=[str(runtime),str(official),str(project/"tests"),str(project)]
import agent
assert Path(agent.__file__).resolve()==(runtime/"agent.py").resolve()
assert sha256((runtime/"agent.py").read_bytes()).hexdigest()==ids["candidate_agent"]
modules=("test_dungeon_rescue","test_dungeon_interception","test_dungeon_junction",
         "test_dungeon_room","test_dungeon_corridor","test_equal_charge_routes","test_blooms")
suite=unittest.defaultTestLoader.loadTestsFromNames(modules)
result=unittest.TextTestRunner().run(suite)
assert result.wasSuccessful() and result.testsRun>0 and not result.skipped
