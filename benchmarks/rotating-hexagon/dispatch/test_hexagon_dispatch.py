from io import BytesIO
import unittest
from unittest.mock import patch

from PIL import Image
from gga.protocol import Observation

from agent import Agent


class HexagonRouting(unittest.TestCase):
    def setUp(self):
        with BytesIO() as buffer:
            Image.new('RGB', (640, 480), '#bbbbaa').save(buffer, 'JPEG')
            self.image = buffer.getvalue()

    def observation(self, goal):
        return Observation(image=self.image, elapsed_s=.2, frame=4, frames=[(.2, self.image)],
                           held={'keys': [], 'buttons': [], 'pointer': None},
                           info=dict(width=640, height=480, controls='Use left and right arrows to rotate.',
                                     description=goal))

    def test_documented_puzzle_skips_unreadable_board_without_scanning_for_a_plane(self):
        actor = Agent()
        obs = self.observation('Rotate the hexagon to connect three pieces of the same color.')
        with patch.object(actor, 'prepare_flight_frame', wraps=actor.prepare_flight_frame) as flight:
            self.assertEqual(actor.step(obs, []).tool, 'skip')
        flight.assert_not_called()

    def test_unrelated_rotation_instructions_still_use_the_ordinary_camera_route(self):
        actor = Agent()
        obs = self.observation('Rotate the dial to follow the moving mark.')
        with patch.object(actor, 'prepare_flight_frame', wraps=actor.prepare_flight_frame) as flight:
            actor.step(obs, [])
        flight.assert_called_once_with(obs)
