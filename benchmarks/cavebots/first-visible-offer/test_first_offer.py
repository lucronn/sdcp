from types import SimpleNamespace
import unittest
from unittest.mock import patch

import agent


class FirstVisibleOfferTests(unittest.TestCase):
    def setUp(self):
        self.manager = agent.CaveManager()
        self.manager.active = True
        self.manager.last = 15.8
        self.order = agent.CaveOrder("inspect site", (396, 284), 15.8, frame=316, hover=(396, 274))
        self.manager.order = self.order
        self.obs = SimpleNamespace(frame=320, elapsed_s=16., image=b"now",
            frames=[(15.95, b"before"), (16., b"now")],
            last_action={"tool":"move", "frame":320, "ok":True, "run_frame":317, "received_frame":317},
            held={"pointer":[660,457]}, info={"fps":20,"grid_frames":4,"width":1600,"height":900})

    def check(self, labels=("site","power","site","power"), balances=(5,1,8)):
        with patch.object(agent, "cave_image", side_effect=lambda picture, **kw: picture), \
                patch.object(agent, "cave_tooltip", side_effect=labels), \
                patch.object(self.manager, "read_balances", return_value=balances):
            return self.manager.decide(self.obs)

    def test_moves_to_purchase_after_same_offer_twice(self):
        self.assertEqual(self.check(), ("press_key", {"key":"q"}))
        self.assertEqual((self.manager.order.point,self.manager.order.tile,self.manager.order.stone),
                         ((396,284),"power",8))
        self.assertEqual(self.manager.order.action,"build")
        self.assertEqual(self.manager.decide(self.obs),("skip",{}))

    def test_missing_label_or_changed_recipe_keeps_order(self):
        for labels in ((None,), ("site", None), ("site","power", None), ("site","power","site","smelter")):
            with self.subTest(labels=labels):
                self.assertEqual(self.check(labels), ("skip", {}))
                self.assertIs(self.manager.order, self.order)
                self.assertEqual(self.manager.last,15.8)

    def test_unread_or_unaffordable_inventory_keeps_order(self):
        for balances in (None, (5,None,8), (5,0,8), (5,1,5)):
            with self.subTest(balances=balances):
                self.assertEqual(self.check(balances=balances), ("skip", {}))
                self.assertIs(self.manager.order, self.order)

    def test_smelter_uses_its_own_cost(self):
        labels=("site","smelter","site","smelter")
        self.assertEqual(self.check(labels, (2,2,5)), ("skip", {}))
        self.assertEqual(self.check(labels, (3,2,5)), ("press_key", {"key":"q"}))

    def test_invalid_receipt_or_recent_strip_cannot_buy(self):
        for field, value in (("tool","skip"),("ok",False),("dropped",True),("replaced",True),
                             ("notice","late"),("error","failed"),("frame",316),("received_frame",321),
                             ("run_frame",319)):
            with self.subTest(field=field), patch.dict(self.obs.last_action, {field:value}):
                self.assertEqual(self.check(), ("skip", {}))
        for name,value in (("frame",324),("held",{"pointer":[660,458]}),("frames",[]),
                           ("frames",[(15.9,b"before"),(16.,b"now")]),
                           ("frames",[(15.95,b"before"),(16.,b"different")])):
            with self.subTest(name=name,value=value), patch.object(self.obs,name,value):
                self.assertEqual(self.check(), ("skip", {}))
        self.assertIs(self.manager.order, self.order)
