# How often does 2048 need to find its grid?

In one 90-second recording, 2048 showed “You win!” from 17 seconds onward. The organizer sent the final picture 365 times. The selected player searched for the grid 365 times during that stretch. The revision searched once. Both players waited on all 365 turns. [Watch the last move and the win screen](https://lucronn.github.io/sdcp/#replay-3c93efaf70d36add)

The grid finder works on a half-size copy of the camera image. The player now keeps the dimensions, full RGB bytes and result of its most recent eligible search. When the dimensions and bytes match, it can reuse the layout or the earlier finding that the detector could not locate a grid. It still reads tile values, the game clock and the last input on every turn. A different sample takes the regular search path. The color test for square candidates now uses the same inclusive bounds on each channel. Each puzzle retains at most 256 KiB of sample bytes. The build starts directly from the selected movement-instructions source. [Reader patch](grid.patch) · [Regression tests](test_repeated_grid_search.py) · [Registered comparison](registration.md)

## Moving board and victory screen

| Section of the 90-second recording | Decisions | Previous CPU | Revised CPU |
| --- | ---: | ---: | ---: |
| Before the final picture | 84 | 1.17 s | 1.15 s |
| Same victory picture | 365 | 5.85 s | 3.27 s |

These are decision-thread CPU seconds on Ubuntu, measured across six alternating pairs of fresh processes. Each process replayed the complete recording. The split is a follow-up measurement prompted by the visible win screen. [Raw timings for each section](win-screen.json) · [Original saved game](cameras.json) · [Diagnostic workflow](https://github.com/lucronn/sdcp/actions/runs/51880400409)

## Complete recordings

| Recording | Decisions | Grid searches, old / new | Mac CPU saved | Ubuntu CPU saved |
| --- | ---: | ---: | ---: | ---: |
| Opening | 149 | 77 / 77 | -2.25% | 0.94% |
| Crowded A | 448 | 256 / 256 | 0.59% | 0.50% |
| Crowded B, including win screen | 449 | 412 / 48 | 49.41% | 35.04% |
| Held-out opening 1 | 149 | 74 / 74 | 7.15% | 1.26% |
| Held-out opening 2 | 149 | 73 / 73 | 6.18% | 1.36% |

Both notebooks returned the same action and parameters as the original game on all 1,344 organizer requests per host. A separate audit compared 892 grid requests, every ordered list of square candidates, geometry, each of the 1,682 board reads including failures, and pending recovery. A negative saving is a slowdown. The two held-out cameras came from the preceding study’s fresh games. Only the recording with the victory screen reused a grid search. On Crowded A, 60 searches found geometry different from the last confirmed layout and produced a readable board. [Mac timings](mac.json) · [Ubuntu timings](ubuntu.json) · [Full audit and paired replay](compare.py)

The sum of the three original Ubuntu camera medians fell by **18.31%**. The revision missed the requirement for 5% on a held-out recording. The candidate remains experimental. [Criteria and checks](ubuntu.json) · [Experimental build and original games](https://github.com/lucronn/sdcp/releases/tag/exact-grid-search)

## Fresh games

| Host and seed | Verified slides, old / new | Highest agreeing pictured score, old / new | Missed decisions, old / new |
| --- | ---: | ---: | ---: |
| Mac, 437009324 | 46 / 46 | 412 / 412 | 0 / 0 |
| Mac, 2491628623 | 45 / 45 | 444 / 444 | 0 / 0 |
| Ubuntu, 437009324 | 45 / 46 | 408 / 408 | 1 / 0 |
| Ubuntu, 2491628623 | 43 / 45 | 440 / 444 | 1 / 0 |

Each version played an independent 30-second game from the same pictured opening and seed within each pair. A verified slide needed an acknowledged keypress and a compatible change in the pictured board. Points come from the highest mutually corroborated score counters. The practice gateway reports zero. The host reports include unresolved moves and any missed frame numbers. [Raw asset digests](archives.json) · [Ubuntu jobs](https://github.com/lucronn/sdcp/actions/runs/51880332351)

## Follow-up during active play

I tried a separate change while the tiles were moving. The player searched near the last confirmed board position and checked all 16 numbers before using it. It made the same **594 decisions** across four replays on Ubuntu and used **3.34–4.83% less CPU**. All four missed the 5% target. [Moving-board comparison and source](https://github.com/lucronn/sdcp/blob/d61243c7045c0512848a3e057006d19944ed0b70/benchmarks/animated-number-merge/identical-grid-observations/NEARBY.md)

## Reproduce

Run `python run.py hosted NEW_DIRECTORY CASE` from this directory using the dependencies in the workflow. Use a registered case name from `cameras.json`, `win-screen`, or `seed-1-previous`, `seed-1-trial`, `seed-2-previous`, `seed-2-trial`. It restores and checks the two original notebook downloads, builds their native helpers and uses the pinned organizer camera or game. To evaluate the recorded comparison, extract the host’s readings archive and run `python evaluate.py EXTRACTED HOST output.json`. [Hosted workflow](../../../.github/workflows/measure-exact-grid-search.yml) · [Notebook and source digests](release.json)
