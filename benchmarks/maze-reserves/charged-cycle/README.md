# Two round trips

I taught SDCP to notice when it has walked between the same two squares twice in each direction. The old loop detector only checked for repeats at 24 charge or less. On the December 9 maze it had 43 left. It was about to start another lap.

[Watch both players](../../../media/practice-demos/maze-charged-cycle/two-round-trips.mp4) · [Measurements](results.json) · [Plan before play](https://github.com/lucronn/sdcp/blob/d1392dcfec2c43c6a16cdd00b8544874faec94a6/benchmarks/maze-reserves/charged-cycle/protocol.md) · [Issue 328](https://github.com/lucronn/sdcp/issues/328)

## Four steps from the stairs

Both players left the same battery with 49 charge on their first attempt. Both took two steps to the right, then went up, down, up and down. At 8.8 seconds, the old player went up again. The new one went down, checked where it landed and turned right onto the stairs.

| December 9 | Selected player | Trial |
| --- | ---: | ---: |
| Moves from battery to stairs | 20 | 8 |
| Time for that walk | 8.0 s | 3.2 s |
| Charge entering floor two | 29 | 41 |
| Food entering floor two | 2 | 2 |
| Flowers caught on floor two | 2 | 1 |
| Charge entering floor three | 4 | 17 |
| First attempt score | 12 | 9 |
| Best score in four minutes | 300 | 300 |

Each flower adds one food. The game multiplies food by floor. Both players ran out of charge on floor three, so the missing flower cost three points on the first attempt. Both did best on their second try with 15 floors and 20 food.

## Four practice mazes

I used the same four boards that exposed the problem. These are development scores. Each score is the highest one visible in four minutes, including retries.

| December 2035 | Selected | Trial | Change | Repeated steps on first attempt |
| --- | ---: | ---: | ---: | ---: |
| 7 | 1,496 | 1,496 | 0 | 2 to 2 |
| 8 | 1,144 | 1,144 | 0 | 25 to 21 |
| 9 | 300 | 300 | 0 | 14 to 3 |
| 10 | 1,855 | 1,924 | +69 | 11 to 9 |

I counted a repeat when the player walked back and forth across an empty edge and spent another charge crossing it again. Across the four first attempts, that count fell from 52 to 35. On December 10 the new player reached floor 37 with 52 food. The selected player reached floor 35 with 53.

I required a score above 300 on December 9 to try this change on new boards. It tied, so I kept the [selected player](../harvest-step/selection.json). [Rule](cycle.patch) · [Tests](test_paid_cycle.py)

## What I checked

I compared the first [Ubuntu trial games](https://github.com/lucronn/sdcp/actions/runs/52116136415) with the [original Ubuntu games](https://github.com/lucronn/sdcp/actions/runs/52111621148). Each game lasted four minutes and drew 4,800 frames. I checked both installations against the source and notebook hashes and all 102 organizer files. The selected player passed 1,039 tests and the trial passed 1,049. [Installation records](series-archives.json) · [Trial release](https://github.com/lucronn/sdcp/releases/tag/maze-charged-cycle) · [Earlier recordings](https://github.com/lucronn/sdcp/releases/tag/maze-second-return)

The opening layouts were distinct. Each pair shared a seed, opening and identical decision pictures through the first different key. The first differences matched the [predictions from the original recordings](original.json). All 1,199 decision pictures and commands matched on December 7. I replayed all 9,592 replies and verified 9,584 receipts. The last reply in each game has no following picture. [Replay checks](check_cycle.py) · [Comparison and landings](measure_cycle.py)

The rule changed one key on each of the other three boards. I verified the following receipts and the pictured landing in each case. On December 8 and 10 that key led straight upstairs. On December 9 it moved the player next to the stairs. The existing player logic took the last step.

I also replayed the trial on four older recordings. All 3,597 replies matched on December 3–5. On December 6 the first difference came at 31.4 seconds. A different key can change everything that follows, so I stopped that replay there. [Earlier checks](earlier.py) · [Results](earlier.json)

## Reproduce

Use the [practice environment](../station-approach/README.md#reproduce) with Python 3.12 and the organizer files in `kit`. Download `practice-source.tar.gz` from the [setup release](https://github.com/lucronn/sdcp/releases/tag/ring-setup-instructions) as `setup.tar.gz` and from the [selected release](https://github.com/lucronn/sdcp/releases/tag/maze-harvest-step) as `selected.tar.gz`. Run from this directory with assertions enabled.

```sh
python -B ../harvest-step/build.py setup.tar.gz kit parent
python -B build.py selected.tar.gz kit trial
python -B check_cycle.py assets trial/installed kit > replayed.json
diff -u original.json replayed.json
python -B earlier.py assets trial/installed kit > controls.json
diff -u earlier.json controls.json
python -B measure_cycle.py assets kit parent/installed trial/installed > measured.json
diff -u results.json measured.json
python -B show_cycle.py assets two-round-trips.mp4 > rendered.json
```

The [film](show_cycle.py) slows the opening moves, marks the four most recent completed steps, and pauses each camera on arrival. The last two pictures come from each player's highest score over all four minutes. [Frame and video hashes](film.json)
