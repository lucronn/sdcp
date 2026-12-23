import unittest
from PIL import Image, ImageDraw
from agent import component_boxes
from hexagon import ColorHexagon, color, connection, read_board, rotating_goal, steering


class ColorHexagonTest(unittest.TestCase):
    def test_requires_the_six_sided_matching_game_and_rotating_controls(self):
        goal = 'rotate the central hexagon to connect three blocks of the same color'
        self.assertTrue(rotating_goal('rotate with the left and right arrow keys',goal))
        self.assertFalse(rotating_goal('rotate with the mouse',goal))
        self.assertFalse(rotating_goal('rotate with the left and right arrows','drive as far as possible'))

    def test_reads_a_touching_piece_and_a_separate_incoming_piece(self):
        img = Image.new('RGB',(256,224),'#ebeff0')
        draw = ImageDraw.Draw(img)
        draw.polygon([(104,112),(116,91),(140,91),(152,112),(140,133),(116,133)],fill='#2c3e50')
        draw.rectangle((116,86,140,90),fill='#ec4431')
        draw.rectangle((109,59,147,63),fill='#ec4431')
        stacks, incoming = read_board(img,component_boxes)
        red = color((236,68,49))
        self.assertEqual(stacks,[[red],[],[],[],[],[]])
        self.assertEqual([(lane,tone) for _,lane,tone in incoming],[(0,red)])
        self.assertIsNone(read_board(Image.new('RGB',img.size,'white'),component_boxes))

    def test_neighbors_wrap_at_the_first_side(self):
        stacks = [[2],[],[],[],[],[2,2]]
        self.assertEqual(connection(stacks,0,2),4)
        self.assertEqual(steering(stacks,0,2),0)

    def test_moves_one_step_towards_a_better_landing(self):
        stacks = [[7,7],[],[],[],[],[]]
        self.assertEqual(steering(stacks,4,7),-1)
        self.assertEqual(steering(stacks,2,7),1)

    def test_a_blank_board_has_no_reason_to_turn(self):
        self.assertEqual(steering([[] for _ in range(6)],4,0),0)
        img = Image.new('RGB',(256,224),'white')
        self.assertEqual(ColorHexagon().decide(img,2,component_boxes),('skip',{}))
