import unittest
from types import SimpleNamespace
from unittest.mock import patch

import agent


class PurchaseRowsTests(unittest.TestCase):
    def check(self, stone, confirmed):
        manager = agent.CaveManager()
        manager.active = True
        site = (76, 92)
        manager.order = agent.CaveOrder("build", site, 1.0, stone=12, tile="power")
        obs = SimpleNamespace(elapsed_s=1.5, frame=30, image=b"test picture", held={},
                              info={"width":1600,"height":900})
        with patch.object(agent,"cave_image") as photo, patch.object(
                manager,"read_balances",return_value=(2,3,stone)), patch.object(
                agent,"cave_tiles",return_value={}) as board:
            self.assertEqual(manager.decide(obs), ("skip", {}))
        self.assertTrue(photo.call_args.kwargs["packed"])
        self.assertFalse(photo.call_args.kwargs["resource_first"])
        self.assertEqual(board.called, confirmed)
        self.assertEqual(site in manager.built, confirmed)

    def test_confirmed_purchase_uses_the_prepared_board(self):
        self.check(6, True)

    def test_unchanged_inventory_keeps_the_purchase_pending(self):
        self.check(12, False)
