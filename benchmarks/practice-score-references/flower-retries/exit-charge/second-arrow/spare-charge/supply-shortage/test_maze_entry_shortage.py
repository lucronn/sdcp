from types import SimpleNamespace
import unittest

from agent import DungeonNavigator, MazeRoomMemory


def room(row):
    return ('#'*31 + row).ljust(600, '#')


class EntryShortageTests(unittest.TestCase):
    def test_nearest_reachable_supply_includes_stairs_and_uses_the_walking_distance(self):
        self.assertTrue(MazeRoomMemory.entry_shortage(room('@..b.>'),2))
        self.assertFalse(MazeRoomMemory.entry_shortage(room('@..b.>'),3))
        self.assertFalse(MazeRoomMemory.entry_shortage(room('@>..b'),1))
        self.assertFalse(MazeRoomMemory.entry_shortage(room('@#b#>'),1))
        # The nearer flower is mobile and cannot certify a stationary refill.
        self.assertTrue(MazeRoomMemory.entry_shortage(room('@f..>'),2))

    def deplete(self,entry,receipt_ok=True):
        memory=MazeRoomMemory()
        for turn,(floor,charge) in enumerate([(1,20),(2,entry),(2,1),(2,0)],1):
            frame=turn*4
            obs=SimpleNamespace(frame=frame,info={'grid_frames':4},
                                last_action={'frame':frame,'ok':receipt_ok or charge!=0})
            memory.observe(list(room('@..b.>')),dict(floor=floor,nutrients=1,battery=charge,score=floor),
                           obs,((5,10),True),True)
        return memory

    def test_valid_depletion_uses_entry_charge_and_preserves_ordinary_reserve_planning(self):
        affordable=self.deplete(4)
        affordable.reserves.enter((2,room('@..b.>')))
        self.assertEqual(affordable.reserves.target,1)
        self.assertIsNone(affordable.recall_target)
        short=self.deplete(2)
        short.reserves.enter((2,room('@..b.>')))
        self.assertEqual(short.recall_target,1)
        self.assertFalse(self.deplete(2,False).saw_entry_shortage)

    def test_changed_entrance_resets_the_layout_permission(self):
        nav=DungeonNavigator()
        first=dict(floor=1,nutrients=1,battery=50,score=1)
        nav.observe_run(list(room('@..b.>')),first,True)
        nav.room_memory.saw_entry_shortage=True
        nav.exhausted=True
        nav.observe_run(list(room('@.b..>')),first,True)
        self.assertFalse(nav.room_memory.saw_entry_shortage)
