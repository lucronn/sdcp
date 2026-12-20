# Five more floors on the July maze

![Two arrows on the original floor-49 picture and the score during each player’s first life.](maze-comparison.png)

On the July 23 practice board, the corrected player scored **4,266** on floor **54**. The selected player scored **3,577** on floor **49**. At 5:53.6 both saw the same picture with seven charge left. The selected player went left and ran out 2.8 seconds later. The corrected player went down, picked up charge three times and reached the next floor in 9.2 seconds. [Selected game](../mac/2026-07-23-selected.tar.xz) · [Corrected game](mac/2026-07-23-trial.tar.xz)

I kept the selected notebook. The corrected player answered **2,995 of 2,999** scheduled turns. It had already reached its peak when a down arrow at 9:58 took **786 ms** to return. The organizer accepted the move, then skipped four opportunities to act. An earlier notebook returned the same arrow on the identical picture in **7.28 ms**. The timed repeat reached 4,320 points and took a different path. In its longest reply the gateway spent 1,454 ms preparing the request and the player spent 1.49 ms choosing a move. [Repeat and clock breakdown](late-reply/) · [Registration](https://github.com/lucronn/sdcp/issues/35#issuecomment-7881689565)

The Mac was shared. A local verification process opened its output file 1.27 seconds before the final turn was written. The original run cannot tell how much that overlap contributed to the delay. [Host timestamps](late-reply/first-attempt-host.json)

| Four-game check | Ordinary turns | Turns with timing enabled | Callback errors |
| --- | ---: | ---: | ---: |
| Mac | 596 / 596 | 596 / 596 | 0 |
| VPS | 596 / 596 | 595 / 596 | 0 |

Every circuit met the selected player’s pictured scores, including 169 in racing, 20 in the maze, two paid buildings and 29 seconds of battle. Flight finished at $540 on Mac and $550 on Linux. The missing VPS turn followed a skip on the opening maze picture. The reply took 175 ms, including 111 ms after the player returned. The earlier selected VPS control returned the same skip on the identical picture in 31 ms and received the next turn. All 361 Mac tests and 350 Linux tests passed. Both active notebook links still point to the selected player. [Scores, timings, test counts and selection](results.json)

The corrected notebook keeps the selected player’s JPEG decoder, all other game players and all 13 non-agent cells. Six maze decision definitions change. On a pictured board with little charge, the player can keep its last affordable route to the stairs instead of chasing a moving flower. [Route changes](maze.patch) · [Mac build](identity.json) · [Linux build](linux/build.json)

The opening check reads the notebook cells into a fresh process, resolves named imports between the packaged modules, and calls `Agent.step` on each original organizer JPEG. It uses the selected notebook’s native libraries after verifying that the other Python cells match the served runtime. The first integration was missing one of 43 named imports. All 42 in the corrected notebook resolve. Both the correction and the selected notebook produced all 16 expected actions, through the first arrow. [Saved pictures](opening.tar.xz) · [Selected replies](opening-selected.json) · [Initial integration](opening-failed.json) · [Corrected replies](opening-corrected.json)

Ordinary test discovery now checks the packaged imports before play. The previously green, broken build fails on both machines with the exact missing name. [All six rebuilt suites](package-check/)

To check a build locally, supply the notebook, a served runtime directory with its native libraries, and the unpacked organizer kit. The command exits unsuccessfully on a missing packaged import, callback error or differing move.

```sh
python opening.py play candidate.ipynb served-runtime organizer-kit opening.tar.xz --require-match
```

The ten-minute score and four-game first attempts have separate release requirements. [Registered protocol](protocol.md) · [Registration on GitHub](https://github.com/lucronn/sdcp/issues/35#issuecomment-7881439912)

To rebuild, create a fresh output directory and point the builder at the source directory containing the selected `agent.py` and `build_submission.py`. On the VPS, the selected source is the `stage` directory inside the earlier qualified build. The builder checks the selected, historical and donor notebook digests before applying the six changes.

```sh
mkdir qualified-route
python ../build.py --keep-reader selected-source verified-notebooks donor.ipynb qualified-route
```
