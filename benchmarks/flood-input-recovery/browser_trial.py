"""Open a seed of the upstream Flood game through the organizer browser."""

from gga.browser import GameBrowser
from gga.spec import GameSpec
from gga.protocol import Observation

CONTROLS = (
    "Click in a square to flood-fill the top left corner with that square's colour."
)
GOAL = "Try to get the whole grid to be the same colour within the given number of moves, by repeatedly flood-filling the top left corner in different colours."


class Seeded(GameBrowser):
    def __init__(self, params, seed, width=820):
        super().__init__(
            GameSpec(
                "external_flood",
                "",
                "",
                GOAL,
                "external-flood/flood.html",
                (width, 700),
                CONTROLS,
                10,
            )
        )
        self.fragment = f"{params}%23{seed}"

    async def _load(self):
        self._url = self._url.split("#")[0] + "#" + self.fragment
        await super()._load()


def observe(browser, jpeg, receipt):
    w, h = browser.viewport
    return Observation(
        jpeg,
        browser.elapsed(),
        dict(
            controls=CONTROLS,
            description=GOAL,
            width=w,
            height=h,
            fps=20,
            grid_frames=4,
        ),
        held=browser.held(),
        last_action=receipt,
        frame=browser.episode_frame,
    )
