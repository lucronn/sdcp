# Two minutes at the Hextris board

The qualifying steering notebook is now the selected contest download. It rebuilt byte for byte in the contest workspace and passed 748 development tests there. Its distributed source passed 746 installed tests. [Download the tested notebook and source](https://github.com/lucronn/sdcp/releases/tag/rotating-puzzle-player) · [Independent scorecard check](https://github.com/lucronn/sdcp/actions/runs/51349639094) · [Independent racing replay](https://github.com/lucronn/sdcp/actions/runs/51349230641)

The steering notebook scored **2,466 against 553** on the August board and **1,414 against 25** in October. In August it was behind 9 to 27 after 30 seconds. By 60 seconds it led 540 to 172. In October the control reached Game Over before the 90-second picture, while the steering player was still alive at the two-minute cutoff. [Watch both complete games at 10× speed](https://lucronn.github.io/sdcp/#replay-7c427d666809580a) · [See the original final score digits](long-scores.png)

| New board | One click and wait | Click and steer | Arrows requested |
| --- | ---: | ---: | ---: |
| August | 553 | 2,466 | 93 |
| October | 25 | 1,414 | 91 |

All four puzzle runs returned 599 decisions and supplied 2,396 camera frames each. The steering totals were 3,880 points against 578. These scores come from the game screen. The practice organizer reported no raw score and wrote zero.

| Public game, 30 seconds | Released racer | Puzzle notebook | Matching decisions | Matching camera frames |
| --- | ---: | ---: | ---: | ---: |
| Off Line | 168 points | 168 points | 149 | 596 |
| Blarglike | 30 points | 30 points | 149 | 596 |
| Cavebots | At least 29 s of survival | At least 29 s of survival | 149 | 596 |
| Asteroid Capitalist | $460 earned | $460 earned | 149 | 596 |

Every pair finished on its first attempt on native Ubuntu. Both organizer save layouts executed all 25 code cells and loaded six native helpers. On the original selected racer's 46 longer recorded roads, the puzzle notebook reproduced all 26,654 decisions. The new public-game pairs cover their first 30 seconds. [All six scorecards](results.json) · [Real saves and original camera archives](archives.json) · [Replayed roads](racing-history.json) · [Release decision](qualification.json)

## Registered conditions

The steering notebook beat the start-only control on both new 30-second boards. Play two more boards for two minutes each, then check all four stock games and both organizer save layouts. [Earlier scores and original notebooks](../README.md) · [Dates, seed salts and playing order](courses.json)

Use the released racer (`f921eb12`) on the stock roster and the pictured-start notebook (`7ae0d88d`) as the puzzle control. The candidate is the existing steering notebook (`db14a4fb`). Check the downloaded files against their published digests. Run the original public games for 30 game seconds each. Require all 149 decisions, the same keys or clicks, 596 matching camera frames and matching scores on each pair. Run the candidate's save cells against both supported organizer input layouts.

Each new puzzle requires all 599 decisions and 2,396 delivered frames. Read the final printed score on the board or game-over screen. Require a higher steering total with no loss on either board. Keep every first attempt. Allow one repeat of a pair only if the original misses scheduled decisions or frames. An unclear score stays unresolved. The contest download changes only if the native comparisons, saves, tests and package rebuild all pass.
