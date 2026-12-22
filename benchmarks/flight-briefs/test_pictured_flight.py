import unittest

from PIL import Image, ImageDraw

from agent import compatible_flight_controls, pictured_flight_screen


class PicturedFlightTests(unittest.TestCase):
    goal = 'Defeat rival spacecraft and keep flying.'
    controls = 'Move using W/A/S/D. Aim with the cursor. Hold the primary button to shoot.'

    def test_companion_controls_and_alternate_spellings(self):
        self.assertTrue(compatible_flight_controls(self.controls.lower(), self.goal.lower()))
        self.assertTrue(compatible_flight_controls(
            'wasd for movement. point the mouse to target. keep the left button down to fire.',
            'destroy the enemy ships.'))

    def test_unavailable_controls_and_different_objectives(self):
        for controls, goal in (
            (self.controls.replace('W/A/S/D', 'I/J/K/L'), self.goal),
            (self.controls.replace('Move using W/A/S/D', 'Use W/A/S/D for the camera. Move using IJKL'), self.goal),
            (self.controls.replace('Hold the primary button to shoot', 'Hold the left button to brake. Right button to shoot'), self.goal),
            (self.controls, 'Load cargo onto rival spacecraft.'),
            (self.controls, 'Lead the enemy spacecraft home. Do not destroy them.'),
        ):
            with self.subTest(controls=controls, goal=goal):
                self.assertFalse(compatible_flight_controls(controls.lower(), goal.lower()))

    def test_menu_needs_two_visible_rims_on_a_dark_field(self):
        field = Image.new('RGB', (200, 125), '#292d35')
        draw = ImageDraw.Draw(field)
        self.assertFalse(pictured_flight_screen(field, (100, 78)))
        draw.line((83, 72, 116, 72), fill='#858585')
        self.assertFalse(pictured_flight_screen(field, (100, 78)))
        draw.line((83, 84, 116, 84), fill='#858585')
        self.assertTrue(pictured_flight_screen(field, (100, 78)))
        self.assertFalse(pictured_flight_screen(field, None))
