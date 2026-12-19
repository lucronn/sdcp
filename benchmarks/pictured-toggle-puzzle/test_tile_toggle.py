import unittest
from io import BytesIO
from types import SimpleNamespace

from PIL import Image, ImageDraw

from tile_toggle import TogglePuzzle, solving_clicks, toggle_goal


def picture(state, size=4, *, offset=0, duplicate=False, blank=False):
    image = Image.new("RGB", (320, 170), (236, 232, 225))
    if not blank:
        draw = ImageDraw.Draw(image)
        for left in ([18 + offset, 184] if duplicate else [18 + offset]):
            top, step = 23, 29
            for y in range(size):
                for x in range(size):
                    color = 233 if state & (1 << (y*size+x)) else 54
                    a, b = left+x*step, top+y*step
                    draw.rectangle((a,b,a+step,b+step), fill=(color,)*3)
            for n in range(size+1):
                x, y = left+n*step, top+n*step
                draw.line((x,top,x,top+size*step), fill=(146,)*3, width=2)
                draw.line((left,y,left+size*step,y), fill=(146,)*3, width=2)
    encoded = BytesIO()
    image.save(encoded, format="JPEG", quality=84)
    return Image.open(BytesIO(encoded.getvalue())).convert("RGB")


def obs(frame, receipt=None):
    return SimpleNamespace(info=dict(width=320, height=170), frame=frame, elapsed_s=frame/20,
                           last_action=receipt or {"tool":"skip", "ok":True, "frame":frame})


class ClickEffects(unittest.TestCase):
    def test_recognizes_the_documented_goal(self):
        controls = "Click a tile to toggle it and its neighbours."
        self.assertIs(toggle_goal(controls, "Light up all tiles."), True)
        self.assertIs(toggle_goal(controls, "Make every square dark."), False)
        self.assertIsNone(toggle_goal(controls, "Make an alternating pattern."))
        self.assertIsNone(toggle_goal("Drag a tile to start.", "Light up all tiles."))

    def test_waits_for_a_unique_pictured_board_and_a_later_receipt(self):
        policy = TogglePuzzle(True)
        for frame in (4,8):
            self.assertEqual(policy.decide(picture(13, duplicate=True), obs(frame))[0], "skip")
        first = picture(13)
        self.assertEqual(policy.decide(first, obs(12))[0], "skip")
        self.assertEqual(policy.decide(first, obs(12))[0], "skip")
        self.assertEqual(policy.decide(first, obs(16))[0], "click")
        next_image = picture(13 ^ (1 << policy.pending[1]))
        policy.decide(next_image, obs(20, dict(tool="click", ok=False, frame=20)))
        self.assertFalse(policy.effects)
        for frame in (24,28,32,36):
            self.assertEqual(policy.decide(picture(0, blank=True), obs(frame))[0], "skip")
        self.assertFalse(policy.effects)
        self.assertIsNone(policy.layout)

    def test_learns_variable_effects_with_delayed_picture(self):
        n = 16
        effects = []
        for cell in range(n):
            x,y = cell % 4, cell // 4
            mask = 1 << cell
            if x < 3 and (x+y)%2 == 0:
                mask |= 1 << (cell+1)
            if y < 3:
                mask |= 1 << (cell+4)
            effects.append(mask)
        target = (1<<n)-1
        state = target
        for k in (0,3,6,10,13):
            state ^= effects[k]
        policy = TogglePuzzle(True)
        requested = []
        receipt = None
        waiting = None
        for frame in range(4,804,4):
            tool, params = policy.decide(picture(state), obs(frame, receipt))
            receipt = None
            if waiting is not None:
                state ^= effects[waiting]
                waiting = None
            if tool == "click":
                self.assertIsNone(waiting)
                col, row = (params["x"]-18)//29, (params["y"]-23)//29
                self.assertTrue(0 <= col < 4 and 0 <= row < 4)
                waiting = 4*row+col
                requested.append(waiting)
                receipt = dict(tool="click", ok=True, frame=frame+4)
            if state == target and policy.pending is None:
                break
        self.assertEqual(state, target)
        self.assertTrue(0 < len(requested) <= 2*n)
        self.assertTrue(policy.effects)
        self.assertTrue(all(effects[cell] == change for cell,change in policy.effects.items()))
        self.assertIsNone(solving_clicks({0:3}, 4))

if __name__ == "__main__":
    unittest.main()
