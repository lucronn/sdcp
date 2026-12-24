from types import SimpleNamespace
from unittest import TestCase

from flash_sequence import FlashSequence, WAIT


class EndOfCueTests(TestCase):
    def player(self):
        game = FlashSequence("yellow")
        game.phase = "listen"
        game.previous_round = ("red",)
        game.frame_size = (100,100)
        game.pads = {"red":(30,30), "blue":(70,70)}
        game.read_lights = lambda lights: lights
        return game

    def step(self, game, frame, lights, *, now=None):
        return game.decide(SimpleNamespace(last_action={},frames=[(frame/20,lights)],
                           elapsed_s=(now if now is not None else frame)/20,
                           info={"fps":20,"width":400,"height":400}))

    def test_repeated_cue_must_end_before_first_click(self):
        game = self.player()
        for n,lights in enumerate((("red",),(),("red",),("red",)),1):
            self.assertEqual(self.step(game,n,lights),WAIT)
        self.assertEqual(self.step(game,5,()),("click",{"x":122,"y":122}))
        self.assertEqual(game.previous_round,("red","red"))

    def test_stale_dark_picture_cannot_start_answer(self):
        game = self.player()
        for n,lights in enumerate((("red",),(),("blue",)),1):
            self.assertEqual(self.step(game,n,lights),WAIT)
        self.assertEqual(self.step(game,4,(),now=5),WAIT)
        self.assertEqual(self.step(game,5,())[0],"click")

    def test_short_sequence_and_unexpected_color_withhold_answer(self):
        game = self.player()
        for n,lights in enumerate((("red",),(),(),(),()),1):
            self.assertEqual(self.step(game,n,lights),WAIT)
        game = self.player()
        self.assertEqual(self.step(game,1,("blue",)),WAIT)
        self.assertEqual(game.phase,"stopped")

    def test_opening_keeps_settling_interval(self):
        game = self.player()
        game.phase, game.previous_round = "opening", ()
        self.assertEqual(self.step(game,1,("red",)),WAIT)
        for frame in range(2,9):
            self.assertEqual(self.step(game,frame,()),WAIT)
        self.assertEqual(self.step(game,10,()),WAIT)  # missing frame interrupts the watch
        self.assertEqual(game.phase,"stopped")
