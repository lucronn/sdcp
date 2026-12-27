# One press instead of 26

SDCP needed to move one column left. After 26 sideways presses it landed one column to the **right** of the target. I gave the first press one more turn to show up. The piece landed in the right place with one press, and the next piece appeared **3.95 seconds sooner**. [Watch the 32-second replay](../../../media/practice-demos/first-shift/wait-one-turn.mp4)

## Three fresh boards

I gave each player three minutes on each board and kept the first attempt. The last two columns isolate the new wait. The numbers link to the original pictures and commands. [Targets set before play](https://github.com/lucronn/sdcp/issues/334) · [Frozen builds and order](https://github.com/lucronn/sdcp/tree/2cb287b29170becfefd878fb5ec500fc38d2020f/benchmarks/falling-blocks/first-shift) · [All results](results.json)

| Rows cleared | Selected | Paired drops | Paired drops + early tap | Add one wait |
| --- | ---: | ---: | ---: | ---: |
| E | [7](e-selected.tar.xz) | [11](e-descent.tar.xz) | [10](e-combined.tar.xz) | [9](e-trial.tar.xz) |
| F | [8](f-selected.tar.xz) | [8](f-descent.tar.xz) | [6](f-combined.tar.xz) | [9](f-trial.tar.xz) |
| G | [6](g-selected.tar.xz) | [6](g-descent.tar.xz) | [9](g-combined.tar.xz) | [11](g-trial.tar.xz) |
| **Total** | **21** | **25** | **25** | **29** |

The new player beat the selected one on all three boards. It lost a row to the previous experiment on E. The four extra rows across E, F and G passed the target for a separate [practice prerelease](https://github.com/lucronn/sdcp/releases/tag/first-shift-wait). These are row counts from three external practice boards. I kept the [current selection](../../maze-reserves/harvest-step/selection.json) until I can verify a private Kaggle save of the new notebook and complete the release checks.

## The first different decision

The camera records a picture every 50 ms. The game asks for a decision every 200 ms. Gravity can show up before an accepted Left or Right. When the same piece drops one or two rows in place, the player checks its last command and the game's response. It waits once if that first press would reach the target and another could go past it. It also checks the pile, shape, held key and pending inputs. [Change](first-shift.patch) · [Tests](test_first_shift.py)

I used board C to reproduce the original mistake and left it out of the totals. Both recordings match the original through frame 852, at 42.60 seconds. The left edge of the piece starts in column four and the target is column three. Columns here start at one. [Previous player](c-combined.tar.xz) · [Revised player](c-trial.tar.xz)

| Board C | Previous | Revised |
| --- | ---: | ---: |
| 42.40 s | Left | Left |
| 42.60 s | Left again | Wait |
| 42.65 s | Column 3 | Column 3 |
| 42.85 s | Column 2 | Column 3 |
| Sideways presses until landing | 26 | 1 |
| Final column | 4 | 3 |
| Next piece appears | 51.60 s | 47.65 s |
| Rows after three minutes | 7 | 12 |
| Covered holes after 35 pieces | 7 | 1 |

On E, F and G the players first disagreed at 5.00, 37.20 and 15.60 seconds respectively. Each pair had identical pictures and commands up to the decision. All three showed the same pattern as C. Both pieces reached the target 50 ms later. At 250 ms only the player that waited was still there.

Over those three games the previous player pressed sideways 483 times and the revised player did it 240 times. On 107 of 112 qualifying repeats the previous player went too far. All 11 qualifying waits ended on target. The later boards developed differently, so only the first change on each board has a direct match. [Frame checks](controls.json) · [Replay code](review.py)

## Checking the count

I initially counted two double clears as singles. On C at frame 3,517 the number of occupied squares went from 40 to 36 to 23. On F at frame 1,537 it went from 30 to 26 to 13. Both times the piece disappeared a picture early. Two rows then vanished and three squares arrived at the top. The counter now checks the complete rows and the exact shifted pile. I reran the earlier comparisons and got their original totals. [Counter](../measure.py) · [Recorded test cases](../test_measure.py) · [Independent landing check](../placement/check_games.py)

All 14 first games lasted three minutes. I reproduced all 12,586 replies and checked all 12,572 following receipts. The final command of each game has only aggregate delivery counts. The organizer reported zero dropped, refused or replaced inputs. I could verify every row, though the final pile on F for the selected player was unclear. I left its placement total blank. [Ubuntu games](https://github.com/lucronn/sdcp/actions/runs/52132178982) · [Scoring code](results.py)

I also replayed the previous eight games and checked 897 decisions on three boards with a different layout. The wait picked out all 100 earlier cases with room to overshoot and excluded 22 at the wall. [Earlier recordings](archive.json)

## Download checks

The [practice notebook and source](https://github.com/lucronn/sdcp/releases/tag/first-shift-wait) passed 1,067 installed tests. I checked all 29 Python files against the notebook, including five compressed files. The full agent reproduced all **3,596** commands in its four recorded games. It also matched the selected notebook on **19,904** earlier requests from other games. [Full agent check](verify_player.py) · [Other games](regression.json)

I played the four starter games for 30 seconds apiece. On each host the trial matched the selected player on all **596 pictures and commands**, with 592 following acknowledgments and zero input timeouts. The scores matched within each host. The asteroid game finished at $590 on Mac and $570 on Ubuntu. The Ubuntu control also matched its earlier recording. Each Ubuntu run verified 102 organizer files. Both save layouts ran 31 cells, built seven libraries and produced one placeholder row each.

The first [Ubuntu download of the selected build](https://github.com/lucronn/sdcp/actions/runs/52133508921/attempts/1) returned HTTP 503 before any game started. I retried the same revision. [Selected run](https://github.com/lucronn/sdcp/actions/runs/52133508921/attempts/2) · [Trial run](https://github.com/lucronn/sdcp/actions/runs/52133523022/attempts/1) · [Ubuntu records and hashes](ubuntu-records.json) · [Scores and clocks](ubuntu.json) · [Mac results](starters.json) · [Mac recording](mac-games.zip)

## Replay the measurements

From this directory, use Python 3.12 with the [organizer dependencies](../../submission-output/public-roster/owned-reader/arm-linux/requirements.txt). The comparison needs FFmpeg for encoding. [Hosted workflow](../../../.github/workflows/practice-first-shift.yml) · [Build identities](package.json) · [Organizer receipts and camera digests](run.json)

```sh
python -B results.py --check
python -B starters.py --check
python -B check_linux.py --check
python -B shift_film.py wait-one-turn.mp4
```

To rebuild the notebooks, use fresh folders for each [pair](pair_games.py). This also runs new games. The check commands below use the original recordings.

```sh
python -B pair_games.py shift-run e shift
python -B pair_games.py reference-run e reference
python -B -c 'from pathlib import Path
from runpy import run_path
run_path("../../four-in-a-row/build.py")["install_helpers"](Path("reference-run/selected").resolve())'
python -B ../early-reveal/make.py reference-run/selected/practice-source.tar.gz reference-run/selected/kit early
set -- reference-run/selected/source early/installed shift-run/descent/installed shift-run/combined/installed shift-run/trial/installed
python -B review.py "$@" --archived --check
python -B review.py "$@" --check
python -B verify_player.py shift-run/trial/installed shift-run/selected/kit
```

The full notebook check uses the [racing reader](../../racing-health/stripe-followup/finish.md), [small and mixed recordings](../../ring-stacking/requested-count/README.md), [larger stack archives](../../ring-stacking/requested-count/archives.json) and [instructions archives](../../ring-stacking/brief/archives.json). Set the corresponding directories below. [Request digests](regression.json)

```sh
BOOK=shift-run/trial/sdcp-contest.ipynb
READER=shift-run/trial/installed
KIT=shift-run/selected/kit
mkdir checks
python -B ../../racing-health/visible-bottom/replay_release.py "$BOOK" "$RACING_READER" "$KIT" > checks/racing.json
python -B ../../maze-reserves/nearby-exit/instructions.py "$BOOK" "$READER" "$KIT" "$INSTRUCTIONS" --package package.json > checks/instructions.json
python -B regression.py checks --mixed "$BOOK" "$READER" "$KIT" "$RINGS" "$STARTERS" "$LARGER" --check
```
