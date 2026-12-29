"""Check crate routes that require a walk or a push along the visible board edge."""
from argparse import ArgumentParser
from io import BytesIO
from pathlib import Path
import sys
import unittest

from PIL import Image, ImageDraw


SIZE = (480, 366)
GOAL = "Use the cyan worker to push the purple crate onto the green target."
CONTROLS = "Use WASD to walk and push one tile at a time."


def picture(player=(4, 2), box=(3, 3), target=(5, 3), *, pitch=42, extra=None, blocked=False,
            floor="#ddddcc", wall="#384353"):
    image = Image.new("RGB", SIZE, "#121928")
    draw = ImageDraw.Draw(image)
    for row in range(7):
        for col in range(7):
            x, y = 70 + col * pitch, 19 + row * pitch
            # The worker can get to the back of the crate only through the top row.
            barrier = col == 3 and row != 3 and (blocked or row > 0)
            if blocked and (col, row) == (1, 3):
                # Otherwise two westward pushes open a way around the crate.
                barrier = True
            corner = row in (0, 6) and col in (0, 1, 5, 6)
            draw.rectangle((x, y, x + pitch - 4, y + pitch - 4), wall if barrier or corner else floor)
            inset = pitch // 5
            face = x + inset, y + inset, x + pitch - inset, y + pitch - inset
            if (col, row) in (player, extra):
                draw.ellipse(face, "#07f1fb")
            elif (col, row) == box:
                draw.rectangle(face, "#9134fa")
            elif (col, row) == target:
                draw.ellipse(face, outline="#26db46", width=5)
    out = BytesIO()
    image.save(out, "JPEG", quality=83)
    return out.getvalue()


def play(data, *, agent=None, frame=4, keys=(), pending=0, controls=CONTROLS, goal=GOAL):
    receipt = {}
    if frame > 4:
        receipt = dict(tool="press_key", ok=True, frame=frame, run_frame=frame - 3,
                       received_frame=frame - 3)
    obs = Observation(data, frame / 20, frame=frame, last_action=receipt,
                      frames=[(i / 20, data) for i in range(frame - 3, frame + 1)],
                      held=dict(keys=list(keys), buttons=[], pointer=None), program_left_s=pending,
                      info=dict(controls=controls, description=goal, fps=20, grid_frames=4,
                                max_steps=200, width=SIZE[0], height=SIZE[1], remaining_s=20))
    action = (agent or Agent()).step(obs, tools(*SIZE))
    validate(action.tool, action.params, *SIZE)
    return action.tool, action.params


class MixedEdges(unittest.TestCase):
    def test_cross_edge_and_push(self):
        positions = [(4, 2), (4, 1), (4, 0), (3, 0), (2, 0), (2, 1), (2, 2), (2, 3), (3, 3)]
        for pitch in (38, 46):
            agent = Agent()
            for i, (player, key) in enumerate(zip(positions, "wwaasssdd", strict=True)):
                with self.subTest(pitch=pitch, player=player):
                    box = (4, 3) if player == (3, 3) else (3, 3)
                    data = picture(player, box, pitch=pitch)
                    self.assertEqual(play(data, agent=agent, frame=4 * (i + 1)), ("press_key", {"key": key}))

    def test_push_to_edge_on_darker_floor(self):
        data = picture((2, 3), (1, 3), (0, 3), floor="#384353", wall="#ddddcc")
        self.assertEqual(play(data, controls="Use arrow keys to move one square."),
                         ("press_key", {"key": "ArrowLeft"}))

    def test_push_binding_and_marker_instructions(self):
        data = picture()
        variants = [
            ("Get the purple crate onto the green marker. Your cyan robot can push but never pull.",
             "Move with the arrow keys. Walk into the crate to push it.", "ArrowUp"),
            ("Guide the cyan robot as it pushes the purple crate to the green target.",
             "Use the arrow keys to get behind the crate and push. You can’t pull it back.", "ArrowUp"),
            ("Get the purple crate onto the green marker. The cyan robot cannot pull crates.",
             "Use WASD to push.", "w"),
        ]
        for goal, controls, key in variants:
            with self.subTest(controls=controls):
                self.assertEqual(play(data, controls=controls, goal=goal), ("press_key", {"key": key}))

    def test_push_prohibitions(self):
        data = picture()
        for ban in ("You can’t push it.", "Never pull or push.", "Never use the arrow keys.", "Pull it back."):
            with self.subTest(ban=ban):
                controls = "Use the arrow keys to get behind the crate and push. " + ban
                self.assertEqual(play(data, controls=controls), ("skip", {}))

    def test_no_wrap_or_ambiguous_objects(self):
        for options in (dict(blocked=True), dict(extra=(2, 2)), dict(target=None), dict(box=None)):
            with self.subTest(options=options):
                self.assertEqual(play(picture(**options)), ("skip", {}))

    def test_conflicts_and_pending_inputs(self):
        data = picture()
        for options in (dict(goal=GOAL + " Avoid the green target."), dict(controls=CONTROLS + " Never walk up."),
                        dict(goal=GOAL.replace("purple", "red")), dict(keys=["w"]), dict(pending=0.1)):
            with self.subTest(options=options):
                self.assertEqual(play(data, **options), ("skip", {}))


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("modules", type=Path)
    cli.add_argument("kit", type=Path)
    args = cli.parse_args()
    sys.path[:0] = [str(args.modules.resolve()), str(args.kit.resolve())]
    from agent import Agent
    from gga.protocol import Observation, tools, validate

    unittest.main(argv=[sys.argv[0]], verbosity=2)
