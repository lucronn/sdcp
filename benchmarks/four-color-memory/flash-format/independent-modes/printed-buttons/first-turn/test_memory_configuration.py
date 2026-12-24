import builtins
import unittest
from unittest.mock import patch

from agent import UnfamiliarGame
from flash_sequence import MenuGrowingPattern


class MemoryConfigurationTests(unittest.TestCase):
    def test_unambiguous_memory_handler_skips_later_handlers_and_can_switch_games(self):
        player=UnfamiliarGame()
        original=builtins.__import__
        def inspect_import(name,*args,**kwargs):
            if name in {"minefield","paddle","growing_trail","falling_blocks","hexagon"}:
                self.fail("Loaded an unrelated handler while configuring the memory game: "+name)
            return original(name,*args,**kwargs)
        with patch("builtins.__import__",inspect_import):
            player.configure("click lake mode to start. click the colored pads in order.",
                             "repeat the growing pattern of flashing pads in order.")
        self.assertIsInstance(player.flash,MenuGrowingPattern)
        player.configure("click to start.","collect the objects.")
        self.assertIsNone(player.flash)
        self.assertIsNone(player.minefield)
