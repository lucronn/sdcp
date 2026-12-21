# The rock that walked away

At 75 seconds, the installed Cavebots player clicked its own Core. Three of five color samples on a passing unit looked like a free rock. The picture 50 milliseconds earlier showed one free-colored sample. The game later displayed the Core tooltip. By the next order six seconds later, the stone count was still 15. [Picture before the click](core-1499.jpg) · [Click](core-1500.jpg) · [Core tooltip](core-1532.jpg) · [Next order](core-1620.jpg)

The trial checks one 13 × 13 region of the previous picture when the selected rock has just three votes and energy is below three. It keeps the ordinary decision if the current reading is stronger or the preceding observation is unusable. On the recorded September inputs its first 374 moves matched. On the 375th it waited. On May all 599 replayed moves matched. [Player change](player.patch) · [September controls](september/replayed.json) · [May controls](may/replayed.json)

## Two fresh games

| Practice board | Player | Dig requests | Verified digs | Paid buildings | Pictured battle |
| --- | --- | ---: | ---: | ---: | ---: |
| September 6 | Installed | 23 | 19 | 1 | 119 s |
| September 6 | Trial | 21 | 19 | 1 | 119 s |
| May 14 | Installed | 23 | 20 | 4 | 119 s |
| May 14 | Trial | 23 | 20 | 4 | 119 s |

On September the installed player next moved the pointer at 81.0 seconds. The trial moved it at 80.2. It made two fewer dig requests and ended with the same number of excavations and paid buildings. On May every move and decision picture matched. Each player answered all 599 turns on each board. The organizer’s numeric score was 0.0 in all four timed practices. The battle duration is a lower bound from visible game pictures.

I kept the installed notebook. I registered a gain in verified digs or paid buildings as the September requirement for trying a separate ten-minute board. The two-minute trial produced neither gain. [Watch the comparison](the-rock-that-walked-away.mp4) · [Rechecked scorecard](results.json) · [Original game data](https://github.com/lucronn/sdcp/releases/tag/cavebots-free-rock)

## Reproduce

Use the [September and May control games and practice source](https://github.com/lucronn/sdcp/releases/tag/cave-dig-history) and the [trial notebook and game overlays](https://github.com/lucronn/sdcp/releases/tag/cavebots-free-rock). Extract each base game into an empty directory, then extract that month’s trial archive into the same directory. The overlay replaces the control receipts and adds the JPEGs unique to the trial. Check the archive digests in the [September receipt](september/gateway.json) and [May receipt](may/gateway.json).

To rebuild the contestant, extract the practice source into an empty directory, apply `player.patch` there with `patch -p0`, and run `python build_submission.py candidate.ipynb` there. The resulting notebook must match the [frozen identity](identity.json). The source suite passed 442 tests, including missing, stale and mismatched picture history. [Regression tests](test_low_energy_free.py) · [Suite result](suite.txt)

With the organizer kit and its Python environment, launch a fresh two-minute game using [the same practice command](../play_cave.py). Run `python verify.py --check` from this study to recheck the archived controls, dig evidence and stone payments. The [complete run checker](retain_game.py) also replays the dig recorder against all original JPEGs. [Registration](registration.md) · [Experiment issue](https://github.com/lucronn/sdcp/issues/74)
