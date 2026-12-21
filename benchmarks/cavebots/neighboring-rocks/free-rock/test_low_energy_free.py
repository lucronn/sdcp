import unittest
from io import BytesIO
from types import SimpleNamespace

from PIL import Image

from agent import CAVE_BLOCK_PROBES, CAVE_ROCKS, transient_free_rock


def jpeg(color, size=(960, 540)):
    data = BytesIO()
    Image.new('RGB', size, color).save(data, 'JPEG')
    return data.getvalue()


class FreeRockHistoryTest(unittest.TestCase):
    def setUp(self):
        self.point = (428, 284)
        self.image = Image.new('RGB', (960, 540))
        self.free = CAVE_ROCKS['free']
        for dx, dy in CAVE_BLOCK_PROBES[:3]:
            self.image.putpixel((428 + dx, 284 + dy), self.free)
        self.current = jpeg((60, 60, 60))
        self.before = jpeg((10, 10, 10))

    def transient(self, history=None, **fields):
        obs = dict(info=dict(fps=20, grid_frames=4, width=960, height=540),
                   elapsed_s=1., frame=20, image=self.current,
                   frames=[(.95, self.before), (1., self.current)] if history is None else history)
        return transient_free_rock(SimpleNamespace(**(obs | fields)), self.image, self.point)

    def test_three_current_votes_require_a_previous_free_tile(self):
        self.assertTrue(self.transient())
        self.assertFalse(self.transient([(.95, jpeg(self.free)), (1., self.current)]))
        self.image.putpixel((434, 284), self.free)
        self.assertFalse(self.transient())

    def test_invalid_or_missing_history_preserves_the_action(self):
        for history in ([], [()], [(), ()], [(.9, self.before), (1., self.current)],
                        [(.95, self.before), (1., self.before)], [(.95, b'broken'), (1., self.current)],
                        [(.95, jpeg((10, 10, 10), (480, 270))), (1., self.current)]):
            with self.subTest(length=len(history)):
                self.assertFalse(self.transient(history))
        self.assertFalse(self.transient(frame=24))
        self.assertFalse(self.transient(elapsed_s=2.))
