# Two flags and a safe square

On the first unseen board the previous player opened 7 squares. The new one opened **all 80 safe squares in 26.5 seconds**. The final picture showed the 20 mines still covered. Every numbered clue agreed with those 20 positions. The game displayed no win banner. On the second board the new player opened **5**, up from 1. That was as far as the visible clues and three hints took it. [Watch the 25.6-second comparison](visible-help.mp4) · [First unseen board](visible-help.mp4#t=8) · [Second unseen board](visible-help.mp4#t=21.1) · [Finished board](trial-d/finish.jpg)

| Unseen board | Clues alone | Clues + help | Flags placed by help | Safe clicks proved after opening | Original games and measurements |
| --- | ---: | ---: | ---: | ---: | --- |
| D | 7 | 80 | 3 | 40 | [Clues alone](incumbent-d/game.tar.gz) · [With help](trial-d/game.tar.gz) · [Checked moves](trial-d/score.json) |
| E | 1 | 5 | 3 | 4 | [Clues alone](incumbent-e/game.tar.gz) · [With help](trial-e/game.tar.gz) · [Checked moves](trial-e/score.json) |

On the calibration board, the corner showed a 2 with three covered neighbors. I pressed the question mark once. A red flag appeared on one neighbor, and the two counters fell from 3 to 2 hints and from 20 to 19 flags. A second hint marked another neighbor. The trial clicked the only neighbor left. The original camera showed it safely open 0.25 game seconds after the input was applied. It had no evidence for that click without the flags. [Calibration moves and pictures](calibration/score.json) · [Original diagnostic](probe/score.json) · [Question mark before the press](probe/opening.jpg)

Across the two fresh games the checker verified all 44 square clicks after the opening against the visible clues and flags. For 4 of those clicks, removing the flags from the same picture made a mine possible. The entrant and the independent checker both worked from the original screenshots. The independent checker used a hand-read picture of the black 5 on board E to recognize that glyph. The contestant was already frozen. All four fresh runs answered 299 of 299 decisions. Replaying them and the complete calibration from fresh notebooks reproduced 1,495 decisions. [Four-game comparison](results.json) · [Printed 5 and original frame](extra-clue.json)

## Release checks

The four standard 30-second games produced the same 596 actions and pictures as the previous public release. The packaged notebook repeated the first fresh minefield and cleared all 80 safe squares again. All 299 of its controls and 299 of its 299 decision pictures matched that original run. The source package and the installed source each passed 515 tests. The original Mac games also reproduced every control on native x86-64 Linux. [Download the release](https://github.com/lucronn/sdcp/releases/tag/pictured-minefield-help) · [Four-game comparison](stock.json) · [Installed-file repeat](installed-repeat.json) · [Original repeat game](repeat-d/game.tar.gz) · [Selection record](selection.json) · [Linux replay](https://github.com/lucronn/sdcp/actions/runs/50938530747)

A follow-up on the cleared board traced the game’s win message to the final flag. [See the original pictures and replay](../flag-finish/)

## How the result was checked

Both players used the same contest gateway and the same pinned copy of Faisal Akhtar’s Minesweeper. The game supplied only its written rules, ordinary JPEG frames and action receipts to the players. The candidate located a printed question mark, equals sign and remaining count below the detected grid. It accepted a hint only after an acknowledged press, a one-step drop in the count and one new flag. It then used the displayed numbers to decide which squares to open. [Player source](minefield.py) · [Frozen notebooks and fixture fingerprints](frozen.json) · [Game and license](../GAME-LICENSE)

The independent checker compared the footer with four manually read calibration pictures. It compared each covered square with the original plain square and the actual flag in the single-button diagnostic. For each post-opening square click it checked whether a mine could fit there under the pictured neighbor counts, first without and then with the game’s flags. It also checked the action receipt and found the square open in a subsequent picture. A hint paid for a flag even if that flag unlocked no move. The public organizer returned an empty raw score and saved zero, so the comparison counts pictured squares. [Checker](score.py) · [Four original counter readings](counter-witnesses.json) · [One-button diagnostic](probe/game.tar.gz) · [Calibration run](calibration/game.tar.gz)

## Reproduce it

From the repository root, with Python 3.12 and FFmpeg, the following commands check the notebook source, the board logic, the original six game archives and the film. The film check compares 36 grid or counter regions from the encoded video against the original captures.

```sh
python -m pip install 'Pillow==13.0.0' 'numpy==2.5.5' 'polars==2.2.0' 'z3-solver==4.15.4.0'
study=benchmarks/pictured-minefield/visible-help
python "$study/rebuild.py"
(cd "$study" && python -m unittest test_minefield_help)
python "$study/results.py"
python "$study/movie.py" --check
```

To play fresh games, stage the organizer and the external game using the [parent study’s instructions](../README.md#reproduce-the-comparison). That procedure creates the SDK and the practice runner in a temporary directory. The original games in this study ran on an Apple M4 with Chromium 148.0.7778.96.

```sh
python "$study/replay.py" "$work/minefield-kit"
python "$study/play.py" "$work/organizer/source" "$work/minefield-kit" "$work/new-help-games"
```

[515-test source run](source-tests.txt) · [Recorded decisions replayed from fresh notebooks](replays.json) · [Registered dates and release conditions](registration.md) · [Notebook frozen before the new boards](https://github.com/lucronn/sdcp/issues/103#issuecomment-7932007202)
