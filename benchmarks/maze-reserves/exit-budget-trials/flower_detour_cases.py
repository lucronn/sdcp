import unittest

from agent import MazeReserves, dungeon_charge_plan, rescue_flower

# Recorded entrance-side junction on floor thirteen of the April practice maze.
ROOM = "".join(
    """
##############################
##############################
###########....#######.......#
#####..........#######.......#
##......###b...#######.......#
##......##############...>f..#
##.........###########...@.b.#
##...........................#
##.........###################
##.......#####################
##.......#####################
##.....b.#####################
#######..#####################
#######..#####################
####.......###################
####.......###################
####.....f.###################
####....f..###################
####.......###################
##############################
""".split()
)


class FlowerDetourTests(unittest.TestCase):
    def test_two_saved_steps_buy_more_charge_than_extra_catch_chance(self):
        at, stairs = ROOM.index("@"), ROOM.index(">")
        batteries = tuple(i for i, x in enumerate(ROOM) if x == "b")
        terrain = bytes(x == "#" for x in ROOM)
        self.assertEqual(
            dungeon_charge_plan(terrain, batteries, at, stairs, 16)[:2],
            (17, "ArrowRight"),
        )
        self.assertEqual(
            rescue_flower(ROOM, at, stairs, 16, {}, minimum_chance=0.35), "ArrowDown"
        )
        reserves = MazeReserves()
        self.assertIsNone(reserves.route(ROOM, at, stairs, 16, "ArrowDown", {}))
        reserves.target = 23
        self.assertEqual(
            reserves.route(ROOM, at, stairs, 16, "ArrowDown", {}), "ArrowRight"
        )

    def test_lower_cost_and_adjacent_pickups_keep_the_chase(self):
        at, stairs = ROOM.index("@"), ROOM.index(">")
        batteries = tuple(i for i, x in enumerate(ROOM) if x == "b")
        terrain = bytes(x == "#" for x in ROOM)
        for budget, key in [(15, "ArrowRight"), (17, "ArrowUp")]:
            self.assertEqual(
                rescue_flower(
                    ROOM,
                    at,
                    stairs,
                    16,
                    {},
                    minimum_chance=0.35,
                    exit_route=(terrain, batteries, budget, key),
                ),
                "ArrowDown",
            )
        adjacent = list(ROOM)
        adjacent[at + 1] = "f"
        reserves = MazeReserves()
        reserves.target = 23
        self.assertEqual(
            reserves.route(adjacent, at, stairs, 16, "ArrowDown", {}), "ArrowRight"
        )
