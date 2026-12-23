# An unfamiliar rotating puzzle

The selected notebook never left the Hextris menu in either of its two attempts. One change let it recognize and click the play triangle. A second let it turn the board toward matching colors. On the two new boards, steering raised the scores from **9 to 27** and **27 to 34**. [Watch both players for 32 seconds](https://lucronn.github.io/sdcp/#replay-7e2ee5e83a98148c) · [See the original score digits](closing-scores.png)

| Board | Click once, then wait | Click and steer | Turns accepted |
| --- | ---: | ---: | ---: |
| December, Mac | 9 | 54 | 8 |
| January, Mac | 75 | 75 | 17 |
| March, Mac, new | 9 | 27 | 12 |
| May, Mac, new | 27 | 34 | 13 |
| March, Ubuntu repeat | 9 | 27 | 12 |

All twelve practices ran for 30 game seconds, returned 149 decisions and delivered 596 camera frames. The game first pictured the board at frame 9, 0.45 seconds in, on every run that clicked play. The four Mac boards had distinct seeds and different picture sequences. Ubuntu repeated the March layout on another machine. Hextris printed the scores in the table. The practice organizer supplied no raw score and wrote zero to its submission file on every run. [All scorecards and accepted commands](results.json) · [Original Ubuntu run](https://github.com/lucronn/sdcp/actions/runs/51343837919)

Replaying each notebook's puzzle policy from the saved camera and public controls reproduced all 1,788 decisions. Of 62 accepted arrows, the next pictures showed an unambiguous one-face rotation in the requested direction 48 times. The other 14 had no unique stack match within the measurement window. [Turn-by-turn camera evidence](replay-steering.json) · [Two experimental notebooks, sources and original recordings](https://github.com/lucronn/sdcp/releases/tag/rotating-color-puzzle-trials)

## How the game was chosen

The selected contest notebook gets the same organizer camera and action tools it uses for racing. In this game the player rotates a hexagon to join three or more blocks of the same color. The anonymous entry supplies the goal and controls. The first attempt runs 30 game seconds before any work on a puzzle-specific driver. Inspect the opening, middle and ending pictures, the original accepted actions and the complete decision clock. If the entrant stays at the opening, try one pictured start gesture in a separate diagnostic. [Selected contest download](https://github.com/lucronn/sdcp/releases/tag/next-contact-racer)

Hextris was created by Logan Engstrom, Garrett Finucane, Noah Moroze and Michael Yang. This fixture pins their February 2022 revision. It adds an offline content policy to the local HTML. The game's scripts, images, styles and notices come from the original archive. [Upstream source and license](https://github.com/Hextris/hextris/tree/3f4847dc8fd7dab3d1c87e6324b9159d92fbd396) · [Staging code and archive digest](stage.py)

## The first attempt and the registered start trial

On ARM64 macOS the release returned all 149 decisions. Every one was a skip. All 596 delivered pictures showed the same opening. There was a bright triangular play symbol in the middle. The existing label reader found no button at any of three resolutions. The new trial recognizes an unnamed, documented click-to-start instruction, finds a single enclosed right-pointing triangle and clicks inside it once. It has no game-specific key sequence or score reader. [Exact participant change](player.patch) · [Frozen notebooks](builds.json)

Use the December 23 course with salt `rotation-first-public` for the same-seed trial. Also play both notebooks on January 9 with salt `rotation-next-public`. Confirm the click was accepted, the menu disappeared and whether any actual puzzle moves or points followed. Preserve every result and the original opening, middle and last pictures. The timeout is 30 game seconds for each entrant.
