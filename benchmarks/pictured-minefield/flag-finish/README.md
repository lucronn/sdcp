# The last flag

Both runs opened all 80 safe squares in 26.5 game seconds. The released player stopped there with three flags on the board. On the same board, a separate diagnostic used the flag button to mark the 17 remaining mines. The game displayed **YOU WIN!** at **46.7 seconds**, as soon as the final flag appeared. Both runs produced an empty raw organizer score and a saved practice score of zero. [Watch the 29-second comparison](last-flag.mp4) · [Jump to the last flag](last-flag.mp4#t=25) · [Original final picture](first/finish.jpg)

| On the same practice board | Released notebook | Flag-button diagnostic |
| --- | ---: | ---: |
| Safe squares opened | 80 / 80 | 80 / 80 |
| Final flags on the board | 3 | 20 |
| Win message visible | No | Yes, at 46.7 s |
| Decisions delivered | 299 / 299 | 299 / 299 |
| Organizer score saved | 0 | 0 |

The first 532 camera frames matched exactly. At frame 532, the diagnostic recognized the released player's final picture and pressed the flag button. The button returned to its original appearance after each mark. The diagnostic selected it 17 times and placed 17 flags. The independent checker used the printed neighbor counts to prove that all 20 covered squares were mines. It matched each placement to an accepted input and a pictured pennant. The final lettering stayed on screen for the rest of the recorded game. [Original released game](../visible-help/trial-d/game.tar.gz) · [Diagnostic game and all camera frames](first/game.tar.gz) · [Input and picture comparison](result.json) · [Organizer receipt](first/gateway.json)

This was one previously played board in Faisal Akhtar’s Minesweeper, run through the public competition practice gateway. The diagnostic waits for that board’s exact solved picture. The downloadable contestant is the earlier hint-reading notebook. [Study registered before play](https://github.com/lucronn/sdcp/issues/104) · [Released notebook](https://github.com/lucronn/sdcp/releases/tag/pictured-minefield-help) · [Practice game and license](../GAME-LICENSE)

## Reproduce the checks

From the repository root with Python 3.12, FFmpeg and the [picture-checking dependencies](../visible-help/README.md#reproduce-it), run the commands below. The first rebuilds the frozen diagnostic, checks the moves and reconciles the raw organizer result with the saved score. The second checks 37 pairs of pictures from the published film against the original cameras, including the final message.

```sh
python benchmarks/pictured-minefield/flag-finish/check_finish.py
python benchmarks/pictured-minefield/flag-finish/film.py --check
```

To repeat the live game, first stage the [organizer and external practice kit](../README.md#reproduce-the-comparison). Set `work` to that staging directory.

```sh
python benchmarks/pictured-minefield/flag-finish/make_probe.py "$work/flag-probe.ipynb"
python benchmarks/unfamiliar-paddle/play.py "$work/organizer/source" "$work/minefield-kit" \
  "$work/flag-probe.ipynb" "$work/flag-probe-run" board-1 \
  --minutes 1 --day 2027-02-07 --seed-salt visible-help-d
```
