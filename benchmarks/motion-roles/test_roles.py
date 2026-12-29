"""Check motion instructions through the organizer SDK on fresh JPEG observations."""
from io import BytesIO
from pathlib import Path
import sys
import unittest

from PIL import Image, ImageDraw


SIZE = 340, 210
CLICK = "Left-click the moving mint lantern. Red mines marked X briefly freeze your clicks. You can retry misses."
TRAVEL = "Catch the mint lantern as it ricochets through the tunnel. Each catch earns one point."
AIM = "Aim with the mouse and left-click the mint target. Each hit earns one point."
LIGHT = "Hit the moving mint bullseye to light the lamps. The red discs marked X briefly stun you."


def packet(controls, goal, *, stationary=False, crossing=False, double=False, ring=False, color="#43eab8"):
    frames = []
    for tick in range(1, 5):
        image = Image.new("RGB", SIZE, "#232837")
        draw = ImageDraw.Draw(image)
        # The score lamp is the largest same-color shape in the frame.
        draw.ellipse((214, 5, 254, 45), fill=color)
        x = 174 if stationary else 194 - 5 * tick
        draw.ellipse((x - 12, 93, x + 12, 117), fill=color)
        if ring:
            draw.ellipse((x - 7, 98, x + 7, 112), fill="#232837")
            draw.ellipse((x - 4, 101, x + 4, 109), fill=color)
        if double:
            other = 50 + 4 * tick
            draw.ellipse((other - 11, 146, other + 11, 168), fill=color)
        # The moving hazard covers the predicted point halfway through the delay.
        hx, hy = (154, 21 + 14 * tick) if crossing else (270, 135)
        draw.ellipse((hx - 11, hy - 11, hx + 11, hy + 11), fill="#ee2530")
        for sign in (-1, 1):
            draw.line((hx - 5, hy - 5 * sign, hx + 5, hy + 5 * sign), fill="white", width=2)
        stream = BytesIO()
        image.save(stream, format="JPEG", quality=95, subsampling=0)
        frames.append((tick / 20, stream.getvalue()))
    info = dict(controls=controls, description=goal, width=SIZE[0], height=SIZE[1], fps=20, grid_frames=4)
    return Observation(frame=4, elapsed_s=.2, image=frames[-1][1], frames=frames, info=info)


def play(obs):
    answer = Agent().step(obs, tools(*SIZE))
    validate(answer.tool, answer.params, *SIZE)
    return answer


class ClickRoles(unittest.TestCase):
    def check_hit(self, controls, goal, **options):
        hit = play(packet(controls, goal, **options))
        self.assertEqual(hit.tool, "click")
        self.assertEqual(hit.params.get("button", "left"), "left")
        self.assertAlmostEqual(hit.params["x"], 154, delta=2)
        self.assertAlmostEqual(hit.params["y"], 105, delta=2)
        self.assertEqual(play(packet(controls, goal, crossing=True, **options)).tool, "skip")

    def test_unquantified_name_and_alternate_name_in_either_field(self):
        for first, second in ((CLICK, TRAVEL), (AIM, LIGHT)):
            for controls, goal in ((first, second), (second, first)):
                with self.subTest(controls=controls):
                    self.assertEqual(target_colors(controls, goal, COLOR_NAME), ("mint", "red"))
                    self.check_hit(controls, goal)

    def test_motion_can_be_in_the_description_alone(self):
        for name in ("kite", "satellite", "raindrop"):
            controls = f"Use your mouse to aim, then click the cyan {name}. Avoid red traps. Misses cost nothing."
            for goal in (f"The cyan {name} glides across the valley. Each hit is worth two points.",
                         f"Tag the cyan {name} as it bounces off the walls for a point."):
                with self.subTest(goal=goal):
                    self.check_hit(controls, goal, color="#18ddea")

    def test_attach_a_consequence_only_to_its_hazard(self):
        for danger in ("Red bombs marked X lock your cursor briefly.",
                       "Avoid red traps that temporarily disable your mouse.",
                       "Ignore red decoys. They block your shots for 0.6 seconds.",
                       "Hitting a red circle marked by a cross costs you one point."):
            with self.subTest(danger=danger):
                self.check_hit("Click the moving mint sphere. " + danger, "Light the lamps. One point per hit.")
        for text in ("They stun you.", "Each freezes your input.", "A mint disc blocks clicks.",
                     "Red mines briefly freeze your clicks unless lit."):
            self.assertEqual(target_colors(AIM, LIGHT.split(".")[0] + ". " + text, COLOR_NAME), (None, None))

    def test_score_and_retry_advice_cannot_bind_a_gesture(self):
        for controls in ("Aim with the mouse.", "A click earns one point.", "First click starts the timer.",
                         "Never click a red trap.", "You may retry missed shots.", "Red discs freeze your clicks."):
            with self.subTest(controls=controls):
                self.assertEqual(play(packet(controls, LIGHT)).tool, "skip")

    def test_local_name_needs_corroboration(self):
        for goal in ("Each hit earns a point.", "Hit the moving mint beacon.", "Catch the blue lantern.",
                     "Catch the mint firefly.", "Catch the mint lantern and the mint target."):
            self.assertEqual(play(packet(CLICK, goal)).tool, "skip")
        for name in ("mine", "trap", "lamp", "click", "button", "unless", "red"):
            with self.subTest(name=name):
                self.assertEqual(play(packet(CLICK.replace("lantern", name),
                                             TRAVEL.replace("lantern", name))).tool, "skip")

    def test_conflicting_subjects_and_exclusions(self):
        for more in ("Avoid mint discs.", "Do not hit the mint bullseye.", "Click the blue target.",
                     "A mint target briefly stuns you.", "A red circle moves across the screen.",
                     "Each hit moves the drone to another lane."):
            self.assertEqual(play(packet(AIM, LIGHT + " " + more)).tool, "skip")
        self.assertEqual(play(packet("Click the moving mint balloon.", "Hit the moving mint drone.")).tool, "skip")

    def test_extra_controls_and_conditions_are_never_reduced_to_clicks(self):
        for replacement in ("right-click", "double-click", "click and hold", "drag", "never click", "do not click"):
            with self.subTest(replacement=replacement):
                self.assertEqual(play(packet(AIM.replace("left-click", replacement), LIGHT)).tool, "skip")
        for extra in ("unless the tunnel is dark", "after a beep", "only when the lamp is lit",
                      "if safe", "with the right mouse button", "and press Space"):
            for field in (CLICK, TRAVEL):
                amended = field[:-1] + " " + extra + "."
                controls, goal = (amended, TRAVEL) if field == CLICK else (CLICK, amended)
                self.assertEqual(play(packet(controls, goal)).tool, "skip")

    def test_incomplete_ambiguous_or_busy(self):
        for command, goal in ((CLICK, TRAVEL), (AIM, LIGHT)):
            for options in (dict(stationary=True), dict(double=True)):
                self.assertEqual(play(packet(command, goal, **options)).tool, "skip")
            missing = packet(command, goal)
            missing.frames.pop(1)
            self.assertEqual(play(missing).tool, "skip")
            for key, value in (("held", {"keys": ["a"]}), ("program", [{"buttons": ["left"]}]),
                               ("program_left_s", .1), ("frame", 8)):
                obs = packet(command, goal)
                setattr(obs, key, value)
                self.assertEqual(play(obs).tool, "skip")

    def test_concentric_rim_and_core_are_one_moving_subject(self):
        self.check_hit(AIM, LIGHT, ring=True)
        self.assertEqual(play(packet(AIM, LIGHT, ring=True, double=True)).tool, "skip")

    def test_partial_overlap_and_diverging_centers_do_not_make_one_subject(self):
        times = (1, 2, 3, 4)
        for offsets in ((14, 14, 14, 14), (4, 4, 4, 4), (-6, -4, -2, 0)):
            history = []
            for tick, offset in zip(times, offsets):
                x = 60 + 5 * tick
                history.append([(x, 100, 30), (x + offset, 100, 12)])
            with self.subTest(offsets=offsets):
                self.assertIsNone(intercept(history, times, 4, SIZE, moving=True, unique=True))


if __name__ == "__main__":
    sys.path[:0] = [str(Path(path).resolve()) for path in sys.argv[1:3]]
    from agent import Agent, COLOR_NAME
    from gga.protocol import Observation, tools, validate
    from targeting import intercept, target_colors
    unittest.main(argv=sys.argv[:1], verbosity=2)
