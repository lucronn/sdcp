# A second move before the tiles stop

The player gets four pictures per decision. I was using the last one to check for movement. Sometimes the tile had crossed the gap and left it again. I found 21 extra crossings on the second board alone. [Picture-by-picture check](observed.json)

I changed the player to use the other three pictures too. It checks that the game accepted the last key, that the board stayed in place and that a tile crossed the expected gap. Before it commits to a direction, it tries both possible new tile values on every empty square. It waits if the best remaining moves tie. It needs to see the actual intermediate board before it can continue the sequence.

## What changed in 30 seconds

Each cell shows confirmed merge points. The players saw the same first picture and instructions on each board. Each complete run had 149 decisions at five per second. Every unverified press earned zero.

| Board | Previous player | First motion build | Revised choice |
| --- | ---: | ---: | ---: |
| First | [452](../settled-slides/before.json) | [488](first.json) | [804](revised-first.json) |
| Second | [420](second-control.json) | [496](second.json) | [596](revised-second.json) |
| Third | [464](third-control.json) | [440](fresh.json) | [788](revised-third.json) |
| Fourth | [420](fourth-control.json) | — | [788](fourth.json) |

I froze the first build after it won on two boards. It lost **440 to 464** on the third. That made the third board part of development for the next change. [First freeze](freeze.json) · [Third board control](fresh-control.json) · [First direction audit](first-audit.json)

I checked the 87 times it took an extra 200 milliseconds to choose. On 70, the first pick could leave at least one possible board unchanged. On 84, a single direction had the most support among the moves guaranteed to work. I now discard blocked directions before counting the winner. [Every delayed decision](alternatives.json)

That raised the three-board total from **1,336 to 2,188**, a **63.8% gain**. I froze the revision before generating board four. On the complete fourth pair it made 72 confirmed slides to the earlier player's 53. The lead was 368 points. [Second freeze](freeze2.json) · [Builds, seeds and results](results.json)

Across the four complete revised runs the player made **291 verified slides**. A final key in each game ran out of pictures. None of the other presses left a board unchanged. An independent checker used the preceding verified move to test all 287 early directions against 5,240 possible placements. They all moved. Of 35 early requests with at most six open squares after the previous slide, 34 had a verified outcome worth 448 points in total. [Direction audit](audit2.json)

## Where the timing broke

- My first two runs each sent a key that could only arrive when the game ended. I added a time check. Every earlier command was identical on the repeats. [First recording](initial-first.json) · [Second recording](initial-second.json)
- The first revised run on board two missed frame 268 and recorded 536 points. On board three the judge saw a moving tile on a required still frame and left an interior move unverified at 772 points. I kept both records and repeated the affected comparisons serially. One launch also stopped before producing any game pictures. [Missing interval](missing-frame.json) · [Unstable picture](unstable-frame.json)
- The first two tries on board four scored 576 and 768 against 428 each time. They missed decisions at frames 544 and 272 respectively. I recorded a limit of one more paired run with the order reversed. The seed and both notebooks stayed fixed. Only this last pair had complete coverage. This leaves a timing problem to solve even though the revision won the complete pair. [First control](interrupted-control.json) · [First trial](interrupted-trial.json) · [Second control](repeat-control.json) · [Second trial](repeat-trial.json) · [Order and limit](order.json)

## Contest checks

The revised notebook passed 1,112 installed tests, 334 movement cases, 144 moving targets and 232 drag cases. All 596 actions and pictures in the four public starter games matched the scored player. Kaggle completed a private offline CPU run and returned the same 32 Python modules. I picked this notebook for the next submission decision. My ranked entry still scores **0.164**. Four boards of one practice game measure a narrow part of the competition. [Starter comparison](stock.json) · [Private run receipt](hosted.json) · [Ranked entry](../falling-blocks/bar-redraw/leaderboard.json)

## Reproduce the runs

Start in this folder with the [practice dependencies](../unfamiliar-game-coverage/README.md#reproduce-the-trials), the [previous notebook builds and the offline field assets](../settled-slides/README.md#reproduction). Use the reconstructed drag player in `$OUT/trial` and settled-slide notebook in `$OUT/revised`. I played with Python 3.12.11 and Chromium 148.0.7778.96. Each output folder must be new. Run the two players in sequence.

```sh
python3 -B build_motion.py "$OUT/revised/sdcp-contest.ipynb" "$SOURCE" "$OUT/motion"
python3 -B build_motion.py "$OUT/motion/sdcp-contest.ipynb" "$SOURCE" "$OUT/legal" --legal
PYTHONPATH="$OUT/legal/modules:$KIT" python3 -B -m unittest test_motion test_legal
python3 -B verify_results.py
```

The last command rechecks both comparisons and the direction tests against the published press records. To play all four boards again, use the following commands. To reproduce the first frozen comparison, use `motion` in place of `legal` on the first three. The openings are fixed. Camera jitter and later decisions can change a live result.

```sh
for salt in bound-grid-a settled-slides-pair-20261228 visible-movement-470214253cc4c1c2 visible-movement-c3e69ffc6804589b
do
  for book in trial legal
  do
    python -B run_board.py "$RUNS" .. "$OUT/$book-$salt" --salt "$salt" --play "$OUT/$book/sdcp-contest.ipynb"
  done
done
python3 -B check_early.py .. "$OUT"/legal-*/result.json
```

Omit `--play` and the notebook path to remeasure an existing run. [Judge and asset pins](run_board.py) · [Motion patch](motion.patch) · [Legal choices patch](legal.patch) · [Selection checks](verify_results.py) · [Issue 359](https://github.com/lucronn/sdcp/issues/359)
