from types import SimpleNamespace
import unittest
from unittest.mock import patch
from ring_stack import Board,RingStack


class TestRingReceipts(unittest.TestCase):
    def observation(self,frame,image,tool="press_key",ok=True):
        return SimpleNamespace(image=image,frame=frame,last_action={"tool":tool,"ok":ok,"error":None,
                               "frame":frame,"received_frame":frame-3,"run_frame":frame-3})

    def test_new_jpeg_does_not_mean_the_top_ring_has_lifted(self):
        player=RingStack("")
        row=Board((0,0,0,0),0,None,None)
        airborne=Board((0,0,0,0),0,0,None)
        with patch("ring_stack.read_board",side_effect=[row,row,airborne]):
            self.assertEqual(player.decide(self.observation(12,b"before"))[1],{"key":"Space"})
            self.assertEqual(player.decide(self.observation(16,b"changed elsewhere")),("skip",{}))
            self.assertEqual(player.decide(self.observation(20,b"ring is in the air","skip"))[1],{"key":"ArrowRight"})

    def test_a_lost_input_can_be_reissued_on_a_fresh_observation(self):
        player=RingStack("")
        resting=Board((0,0,0),0,None,None)
        with patch("ring_stack.read_board",return_value=resting):
            self.assertEqual(player.decide(self.observation(4,b"before"))[1],{"key":"Space"})
            self.assertEqual(player.decide(self.observation(8,b"changed",ok=False)),("skip",{}))
            self.assertEqual(player.decide(self.observation(12,b"changed","skip"))[1],{"key":"Space"})

    def test_visually_unchanged_board_can_retry_after_one_second(self):
        player=RingStack("")
        with patch("ring_stack.read_board",return_value=Board((0,0,0),0,None,None)):
            first=player.decide(self.observation(4,b"a"))
            self.assertEqual(player.decide(self.observation(8,b"b")),("skip",{}))
            self.assertEqual(player.decide(self.observation(24,b"c","skip")),first)
