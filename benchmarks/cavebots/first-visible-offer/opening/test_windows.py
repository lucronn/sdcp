"""Run the inherited suite against a notebook installed by the game, on both sides of the first debit."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parent


def verify(arm, game, parent_source, kit):
    expected = json.loads((HERE/"notebooks.json").read_bytes())[arm]
    data = (game.parent/(arm+".ipynb")).read_bytes()
    assert sha256(data).hexdigest() == expected
    source, = ["".join(c["source"]).split("\n",1)[1] for c in json.loads(data)["cells"] if c["id"]=="agent"]
    assert (game/"notebook/agent.py").read_text().rstrip("\n")==source.rstrip("\n")
    with TemporaryDirectory() as temporary:
        installed=Path(temporary).resolve()/"installed"
        shutil.copytree(parent_source, installed, ignore=shutil.ignore_patterns("__pycache__","*.pyc"))
        for artifact in (game/"notebook").iterdir():
            if artifact.suffix in (".py",".so"):
                shutil.copyfile(artifact, installed/artifact.name)
        saved_workdir=Path.cwd()
        try:
            os.chdir(installed)
            sys.path[:0]=[str(installed),str(installed/"tests"),str(kit)]
            import agent
            from test_first_offer import FirstVisibleOfferTests
            assert Path(agent.__file__).resolve() == installed/"agent.py"
            first_setup=FirstVisibleOfferTests.setUp
            def eligible(test):
                first_setup(test)
                if arm=="later":
                    test.manager.built.add((44,28))

            class PurchaseWindows(unittest.TestCase):
                def test_switch_on_confirmed_payment_and_reset(self):
                    case=FirstVisibleOfferTests()
                    first_setup(case)
                    manager=case.manager
                    for paid in (False,True,False):
                        if paid:
                            manager.built.add((44,28))
                        elif manager.built:
                            manager.reset_battle()
                        manager.active,manager.last,manager.order=True,15.8,case.order
                        with patch.object(manager,"first_site_offer",return_value=None) as offer:
                            self.assertEqual(manager.decide(case.obs),("skip",{}))
                            self.assertEqual(offer.call_count, int(paid == (arm=="later")))

                def test_fallback_can_buy_on_either_side_of_first_building(self):
                    case=FirstVisibleOfferTests()
                    first_setup(case)
                    manager=case.manager
                    for paid in (False,True):
                        if paid:
                            manager.built.add((44,28))
                        manager.order=case.order
                        with patch.object(agent,"cave_tooltip",side_effect=["site","power"]):
                            self.assertEqual(manager.reconcile(None,{},16.6,5,1,8),("press_key",{"key":"q"}))
                            self.assertEqual(manager.order.action,"build")

            with patch.object(FirstVisibleOfferTests,"setUp",eligible):
                suite=unittest.defaultTestLoader.discover("tests")
                suite.addTests(unittest.defaultTestLoader.loadTestsFromTestCase(PurchaseWindows))
                outcome=unittest.TextTestRunner().run(suite)
                if outcome.testsRun!=1001 or outcome.skipped or not outcome.wasSuccessful():
                    raise RuntimeError("Installed policy regression suite failed")
        finally:
            os.chdir(saved_workdir)


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("arm",choices=("opening","later"))
    for key in ("game","parent_source","kit"):
        cli.add_argument(key,type=lambda value:Path(value).resolve())
    verify(**vars(cli.parse_args()))
