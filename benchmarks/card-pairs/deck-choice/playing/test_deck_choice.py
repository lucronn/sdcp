import unittest
from types import SimpleNamespace

from PIL import Image, ImageDraw

from agent import component_boxes, label_error, label_shape, label_shapes
from card_pairs import CardPairs, board_layout, framed_rows, rectangles, sample


def panels(rows, icons=False):
    image = Image.new("RGB", (360, 260), "white")
    draw = ImageDraw.Draw(image)
    n = 0
    for y, xs in rows:
        for x in xs:
            draw.rectangle((x - 23, y - 23, x + 23, y + 23), fill="#404050")
            if icons:
                offset = 4 + 2 * n
                draw.rectangle((x - 15, y - 14, x - 15 + offset, y + 14), fill="white")
            n += 1
    return image


class DeckChoiceTest(unittest.TestCase):
    def setUp(self):
        self.player = CardPairs()
        self.choices = panels(
            [(70, [100, 180, 260]), (150, [100, 180, 260])], icons=True
        )
        self.board = panels(
            [(50, [100, 180, 260]), (125, [60, 140, 220, 300]), (200, [100, 180, 260])]
        )

    def act(self, image, now, brief="Choose any deck", last=None):
        observation = SimpleNamespace(
            elapsed_s=now,
            last_action=last or {},
            info={
                "controls": "Click to turn cards",
                "description": brief,
                "width": image.width,
                "height": image.height,
            },
        )
        return self.player.act(
            image, observation, component_boxes, label_shapes, label_shape, label_error
        )

    def test_single_accepted_choice_then_first_card_on_staggered_board(self):
        self.assertEqual(self.act(self.choices, 0.2)[0], "skip")
        tool, point = self.act(self.choices, 1.0)
        self.assertEqual(tool, "click")
        self.assertLess(abs(point["x"] - 100), 3)
        self.assertEqual(
            self.act(self.choices, 1.2, last={"tool": "click", "ok": True})[0], "skip"
        )
        self.assertEqual(self.act(self.choices, 3.0)[0], "skip")
        tool, point = self.act(self.board, 3.8)
        self.assertEqual(tool, "click")
        self.assertLess(abs(point["y"] - 50), 3)
        self.assertEqual(len(self.player.layout), 10)

    def test_only_choose_from_a_documented_deck_menu(self):
        for t in (0.2, 1.0, 2.0):
            self.assertEqual(self.act(self.choices, t, brief="Match pairs")[0], "skip")

    def test_refused_choice_can_be_retried(self):
        self.act(self.choices, 0.2)
        self.assertEqual(self.act(self.choices, 1.0)[0], "click")
        self.act(self.choices, 1.2, last={"tool": "click", "ok": False})
        self.assertEqual(self.act(self.choices, 3.0)[0], "click")

    def test_changed_pictures_in_the_same_frames_need_a_new_observation(self):
        self.act(self.choices, 0.2)
        changed = self.choices.copy()
        ImageDraw.Draw(changed).rectangle((90, 60, 110, 80), fill="yellow")
        self.assertEqual(self.act(changed, 1.0)[0], "skip")
        self.assertEqual(self.act(changed, 2.0)[0], "click")

    def test_an_obscured_board_tries_quiet_margins_then_reads_presented_cards(self):
        obscured = self.board.copy()
        ImageDraw.Draw(obscured).rectangle((145, 30, 220, 225), fill="tan")
        self.act(self.choices, 0.2)
        self.act(self.choices, 1.0)
        self.act(obscured, 1.2, last={"tool": "click", "ok": True})
        first, point1 = self.act(obscured, 3.0)
        second, point2 = self.act(obscured, 3.8, last={"tool": "move", "ok": True})
        self.assertEqual((first, second), ("move", "move"))
        self.assertNotEqual(point1, point2)
        self.assertEqual(self.act(self.board, 4.6)[0], "click")
        self.assertEqual(
            self.act(self.board, 4.8, last={"tool": "click", "ok": True}),
            ("move", point2),
        )
        self.assertFalse(self.player.memory)

    def test_missing_end_cell_does_not_invent_a_staggered_row(self):
        partial = panels(
            [(50, [100, 180]), (125, [100, 180, 260]), (200, [100, 180, 260])]
        )
        self.assertIsNone(
            board_layout(framed_rows(partial, rectangles(partial, component_boxes)))
        )

    def test_rectangular_rows_share_the_column_measurement(self):
        board = panels(
            [
                (40, [58, 138, 218, 298]),
                (100, [60, 140, 220, 300]),
                (160, [60, 140, 220, 300]),
                (220, [60, 140, 220, 300]),
            ]
        )
        self.act(board, 0.2)
        boxes = self.player.layout
        first_column = [(l + r) // 2 for l, t, r, b in boxes[::4]]
        self.assertEqual(first_column, [60] * 4)

    def test_two_matched_cards_can_pass_over_the_next_row(self):
        self.act(self.board, 0.2)
        locations = self.player.layout
        face = self.board.copy()
        draw = ImageDraw.Draw(face)
        for l, t, r, b in locations[:2]:
            draw.rectangle((l + 2, t + 2, r - 2, b - 2), fill="blue")
            draw.ellipse((l + 12, t + 12, r - 12, b - 12), fill="white")
        self.player.turn = [0, 1]
        self.player.pending = None
        self.player.memory = {i: sample(face, locations[i]) for i in (0, 1)}
        self.player.acted = 1.0
        crossing = face.copy()
        ImageDraw.Draw(crossing).rectangle((20, 102, 320, 148), fill="orange")
        self.assertEqual(self.act(crossing, 2.8)[0], "skip")
        self.assertEqual(self.player.layout, locations)
        clear = self.board.copy()
        draw = ImageDraw.Draw(clear)
        for box in locations[:2]:
            draw.rectangle(box, fill="white")
        self.act(clear, 3.0)
        self.assertEqual(self.act(clear, 3.2)[0], "click")
        self.assertEqual(self.player.finished, {0, 1})
