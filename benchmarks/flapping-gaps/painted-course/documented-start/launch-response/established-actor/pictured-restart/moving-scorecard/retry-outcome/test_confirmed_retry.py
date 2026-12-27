from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import patch
from flap_flight import FlapFlight


class ConfirmedRetryTests(TestCase):
    def setUp(self):
        self.player=FlapFlight("Space","press space to restart after game over.",("Space",True))
        self.player.title=SimpleNamespace(ink=True,features=True)
        self.heading=(4,4,72,19)

    def seen(self, f, receipt=None):
        obs=SimpleNamespace(image=b"now",frames=[((f-1)/20,b"previous")],last_action=receipt)
        return self.player.scorecard_visible(obs,f,4,20,None,lambda raw,width:raw,None)

    def test_check_visible_outcome_after_an_accepted_early_press(self):
        with patch("flap_flight.flight_end_heading",return_value=self.heading):
            self.assertTrue(self.seen(8))
            self.assertFalse(self.seen(12,{"tool":"press_key","ok":True,"run_frame":9}))
            self.assertFalse(self.seen(24))
            self.assertTrue(self.seen(28))
            self.assertFalse(self.seen(32,{"tool":"press_key","ok":True,"run_frame":29}))
            self.assertFalse(self.seen(52))

    def test_no_second_press_without_receipt_or_after_the_heading_leaves(self):
        with patch("flap_flight.flight_end_heading",return_value=self.heading):
            self.assertTrue(self.seen(8))
            self.assertFalse(self.seen(12))
            self.assertFalse(self.seen(32))
        self.setUp()
        with patch("flap_flight.flight_end_heading",return_value=self.heading):
            self.assertTrue(self.seen(8))
            self.assertFalse(self.seen(12,{"tool":"press_key","ok":True,"run_frame":9}))
        with patch("flap_flight.flight_end_heading",return_value=None):
            self.assertFalse(self.seen(32))
