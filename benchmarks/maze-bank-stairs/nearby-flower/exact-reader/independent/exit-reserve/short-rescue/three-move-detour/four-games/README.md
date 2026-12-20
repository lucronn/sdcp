# Four games on Mac and Linux

The repaired maze notebook met the installed player's targets in **all 16 games** and answered **2,384 of 2,384 scheduled turns**. The organizer reported zero dropped, refused or replaced controls. Its score field was empty, so the outcomes below come from the games' own displays. [Scorecard and per-game receipts](results.json)

| Game | Mac, ordinary and profiled | Linux, ordinary and profiled |
| --- | ---: | ---: |
| Off Line | 169 points | 169 points |
| Blarglike | 20 points | 20 points |
| Cavebots | 2 power buildings, 29.0 s observed in battle | 2 power buildings, 29.0 s observed in battle |
| Asteroid Capitalist | $540 | $550 |

![Four final game screens from the ordinary Linux run](four-games.png)

The installed Linux recording missed frame 80 in Cavebots and frame 20 in Asteroid Capitalist. The new player received both frames in both Linux runs. The extra Cavebots picture bridged a gap in the earlier record, extending the continuous observed battle interval from 25.6 to 29.0 seconds. Across both hosts, all **2,380 shared turns** matched the installed player's picture and action. [Installed recordings](../../../../../../../../falling-blocks/placement/rotation/) · [Frame comparisons](results.json)

## Time to return a move

| Game | Mac CPU | Mac full reply | Linux CPU | Linux full reply |
| --- | ---: | ---: | ---: | ---: |
| Off Line | 3.52 ms | 6.70 ms | 2.94 ms | 10.13 ms |
| Blarglike | 4.94 ms | 7.05 ms | 8.50 ms | 16.90 ms |
| Cavebots | 2.05 ms | 3.81 ms | 2.45 ms | 7.87 ms |
| Asteroid Capitalist | 1.81 ms | 4.01 ms | 2.44 ms | 13.32 ms |

Each column gives a median over 149 profiled replies per game. CPU measures the participant thread. The full reply clock starts when the local relay begins preparing a request and stops when it receives the move. In the maze, 24 consecutive pictures were byte-identical to the preceding picture and 124 had changed. Median decision CPU on repeats was **0.07 ms on Mac and 0.12 ms on Linux**. Changed pictures took **5.02 ms and 8.74 ms**, respectively. The first picture has no predecessor. [Timing distributions, including 95th percentiles](results.json)

## The same tests on both hosts

Both native builders reproduced the same notebook and compiled all six helpers. The stock Mac suite had 370 tests. The older Linux suite had 355. Comparing the names found 18 current-only tests covering picture reuse, missed turns, clocks and run reports, and three older flower-navigation tests. I ran the same 370 current tests on both hosts, then ran the three older tests on both. **All 373 distinct tests passed on Apple silicon and x86-64 Linux.** [Current test names](passed-tests.json) · [Suite differences](linux-test-differences.json) · [Mac receipts](mac-shared-suite.json) · [Linux receipts](linux-shared-suite.json) · [Three historical assertions](historical-tests/test_nearby_flower.py)

## What counted

Each host played the four July 23 starter games twice with notebook `0428e64d`, first with normal controls and then with the decision timers on. Each game ran for 30 game seconds and scheduled a reply every four frames. I kept the first attempt in every slot. [Targets registered before play](protocol.md) · [Practice harness](play.py)

The organizer saved the controls and timing of every reply. The verifier joins those records to the saved JPEGs and rereads the race, maze and flight counters. In Cavebots it checks the building name under the pointer, the accepted purchase key and the stone balance before and after. A separate test presents the old balance as the new picture. The verifier rejects that purchase. [Score and timing verifier](check.py) · [Picture readers](pictures.py) · [Purchase regression test](test_pictures.py)

## Reproduce the checks

From this directory, run `python check.py` with Pillow and Polars installed and compare its output with `results.json`. Run `python test_pictures.py` for the purchase check. Each organizer archive contains the original Parquet output, game receipts, picture hashes and sampled score pictures. The profiled archives also include the participant and relay clocks. [Mac ordinary](mac/ordinary.tar.xz) · [Mac profiled](mac/profiled.tar.xz) · [Linux ordinary](linux/ordinary.tar.xz) · [Linux profiled](linux/profiled.tar.xz)

The native rebuild uses the contest project's source tree, the frozen notebook and the unpacked organizer kit. The 177-file manifest identifies the shared source and fixtures. The host receipts identify the organizer files, build scripts and six compiled helpers. [Native suite runner](same_suite.py) · [Input manifest](suite-sources.json) · [Historical test runner](historical_tests.py)
