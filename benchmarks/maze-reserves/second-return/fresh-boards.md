# Can two saved moves help on other boards?

On December 6, a battery detour and a check for repeated moves took my score from 1,032 to 1,075. I learned both tricks on that board. I’m testing them together on the next four practice mazes. [December 6 comparison](README.md) · [Film](../../../media/practice-demos/maze-second-return/one-fewer-return.mp4)

- I picked December 7, 8, 9 and 10, 2035 before playing. Run the [selected notebook](../harvest-step/selection.json) and the [trial](candidate.json) once per date in separate Ubuntu jobs. Take the first four minutes of each game. Retain failed attempts. A failed setup can be retried before the first game starts. [Schedule](series.json)
- Verify the installed files, public notebook and source digests, 102 organizer files and both test suites. I expect 1,039 tests for the selected player and 1,055 for the trial. Require 4,800 frames, 1,199 replayed decisions and 1,198 clean following receipts in each game.
- Require four distinct opening layouts. For each pair check the same seed, opening, clock and identical pictures through the first different command, or through the entire game if the commands match. Replay each player against its own pictures. Check which new choices reached the game and where the player landed. Trace the first different command to a change in the trial. Count a suggested key only if it actually changes play.
- Compare the highest score shown in each game, including retries. I need at least one win, zero losses, a confirmed change and complete checks to consider the trial for further testing. If the scores tie, I’ll count repeated moves and check where the player ran out of time or charge. I’m keeping the current notebook selected during this test.

## Four ties

Both players sent the same commands on all four boards. They got the same pictures back at every decision. The extra 43 points I saw on December 6 stayed on December 6. I kept the [selected notebook](../harvest-step/selection.json). [Original plan](https://github.com/lucronn/sdcp/blob/0a39bba5541c35701f813b36d54cb682ffbc7a45/benchmarks/maze-reserves/second-return/fresh-boards.md) · [Eight games](https://github.com/lucronn/sdcp/actions/runs/52111621148) · [Results](series-results.json) · [Issue 326](https://github.com/lucronn/sdcp/issues/326)

| Practice maze | Selected score | Trial score | Floor at peak | Repeated steps | Smallest charge margin |
| --- | ---: | ---: | ---: | ---: | ---: |
| December 7 | 1,496 | 1,496 | 34 | 2 | 26 |
| December 8 | 1,144 | 1,144 | 26 | 25 | 9 |
| December 9 | 300 | 300 | 15 | 14 | 29 |
| December 10 | 1,855 | 1,855 | 35 | 11 | 4 |

The score is the best shown during four minutes, including restarts. I counted repeated steps only on the first attempt, once per board. Each time SDCP walked from A to B, back to A and then to B again, I counted the last step. All three had to cost one charge each, with a clean input receipt and no pickup.

The new rule redirects a repeated step if it would drop the expected charge at the stairs below four. Across **52 repeated steps**, the player could still afford the shortest walk with at least four charge left after every one, even giving it zero credit for batteries along the way. On December 8 it spent **13 moves** between two squares on floor five. It finished that walk with 35 charge. That left the whole detour outside the rule.

## Two attempts by the selected player

On December 9 I lined up the two visits to the same battery. Both pictures show the same maze, player, flowers, score and 49 charge. They come from different frames. [Watch both attempts](../../../media/practice-demos/maze-retry/six-on-the-retry.mp4) · [Keys, route settings and picture hashes](retry.json)

| From the battery to floor two | First attempt | First retry |
| --- | ---: | ---: |
| First move | Right | Down |
| Moves to the stairs after that first step, by the shortest path | 3 | 3 |
| Moves actually taken, including the first step | 20 | 6 |
| Time on the game clock | 8.0 s | 2.4 s |
| Charge on arrival | 29 | 43 |
| Nutrients on arrival | 2 | 2 |

Going right put the nearest moving flower seven steps away. Going down left it nine steps away. The player broke a tie in favor of the flower, spent much of the walk going up and down and arrived with the same amount of food. After running out on floor three it recognized the opening and tried a different route. On the retry it used the direct route for that first step.

The first attempt peaked at 12 points and the retry reached 300. Choices on later floors also changed. The 14 charge saved here measures just this walk. The video slows down both attempts and pauses the right side when it reaches the next floor.

## Verification

I checked the two installs against the notebook and source hashes and all 102 organizer files in each job. The selected build passed 1,039 tests and the trial passed 1,055. Neither addition suggested a move on these boards. I checked four distinct layouts and matched all 1,199 decision pictures between players on each one. I replayed all **9,592 decisions** from the players’ own recordings and checked **9,584 following receipts**. The final decision in each game has no following picture. [Installations and hashes](series-archives.json) · [Original recordings](https://github.com/lucronn/sdcp/releases/tag/maze-second-return) · [Comparison code](check_return_series.py) · [Film code](show_retry.py)

Use the [practice environment](../station-approach/README.md#reproduce) with the organizer files in `kit`. From this directory, use the source archive from [setup instructions](https://github.com/lucronn/sdcp/releases/tag/ring-setup-instructions) as `setup.tar.gz` and the one from [battery detour](https://github.com/lucronn/sdcp/releases/tag/maze-station-approach) as `detour.tar.gz`.

```sh
python -B ../harvest-step/build.py setup.tar.gz kit parent
python -B build.py detour.tar.gz kit trial
python -B check_return_series.py assets kit parent/installed trial/installed > verified.json
diff -u series-results.json verified.json
python -B show_retry.py assets parent/installed kit six-on-the-retry.mp4 > rendered.json
```
