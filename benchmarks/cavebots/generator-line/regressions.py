"""Run inherited release tests against the actual notebook files installed by the practice server."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

HERE=Path(__file__).resolve().parent


def test(group, game, parent_source, kit):
    pin=json.loads((HERE/"packages.json").read_bytes())[group]
    assert hashlib.sha256((game/"notebook/agent.py").read_bytes()).hexdigest()==pin["agent"]
    with TemporaryDirectory() as temp:
        source=Path(temp).resolve()/"source"
        shutil.copytree(parent_source,source,ignore=shutil.ignore_patterns("__pycache__","*.pyc"))
        for f in (game/"notebook").iterdir():
            if f.suffix in (".py",".so"):
                shutil.copyfile(f,source/f.name)
        before=Path.cwd()
        try:
            os.chdir(source)
            sys.path[:0]=[str(source),str(source/"tests"),str(kit)]
            import agent
            assert Path(agent.__file__).resolve()==source/"agent.py"
            suite=unittest.defaultTestLoader.discover("tests")
            if group=="later":
                from test_first_offer import FirstVisibleOfferTests
                setup=FirstVisibleOfferTests.setUp
                def repeat_purchase(test_case):
                    setup(test_case)
                    test_case.manager.built.add((44,28))
                with patch.object(FirstVisibleOfferTests,"setUp",repeat_purchase):
                    out=unittest.TextTestRunner().run(suite)
            else:
                out=unittest.TextTestRunner().run(suite)
            assert out.wasSuccessful() and not out.skipped and out.testsRun=={"scheduled":994,"later":999}[group]
        finally:
            os.chdir(before)


if __name__=="__main__":
    test(sys.argv[1], *[Path(p).resolve() for p in sys.argv[2:]])
