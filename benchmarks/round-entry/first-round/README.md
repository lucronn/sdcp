# After the first tap

Revision 38 could start a game and spend the rest of the minute watching it. I gave revision 39 a way to use the controls during the first round even if it has no instructions for a retry. **It earned one point on a rematch. Both new games finished 0–0.** [Watch the players side by side](../../../media/practice-demos/first-round/after-the-tap.mp4) · [View the scores and inputs](episodes/summary.json)

## When does it press?

The player reads the supplied instructions and checks the pictures and input receipts. A tap to start must arrive on the next decision, the key must come back up, and the player must see at least two frame changes in the 600 ms after delivery. It looks for another change in the current group of four frames whenever a press comes due.

For a tap gesture it requests 100 ms every 400 ms. For a hold-only gesture it requests 400 ms every 800 ms. Those are the earliest repeats. A skip lets the running input finish. A full second without motion ends this routine. The player tries the opening again when a new game resets the clock. [Player change](first-round.patch) · [Checks on the installed player](test_play.py)

## What happened

I ran each player for one minute per game in a headless browser with the competition interface. These are points read from the four practice games. Kaggle computes the leaderboard score separately on its servers. The target was at least one win and zero losses on the two new games after a minute. Both tied at zero. [Registration](registration.json) · [All eight recordings](episodes/games)

| Game | Test | 30 s, R38 / R39 | 60 s, R38 / R39 | Space presses, R38 / R39 |
| --- | --- | ---: | ---: | ---: |
| BWALLS | Rematch | 0 / 1 | 0 / 1 | 1 / 7 |
| LIFTUP | Rematch | 0 / 0 | 0 / 0 | 1 / 19 |
| COUNT | New | 0 / 0 | 0 / 0 | 1 / 1 |
| DMISSILE | New | 0 / 0 | 0 / 0 | 0 / 0 |

Both players requested the opening at 0.20 s in the first three games. All six taps reached the game at 0.40 s. Revision 38 skipped every remaining turn. In DMISSILE both players skipped every turn, including the first.

| Game | R39’s next request | Key confirmed down | Pictures first differ |
| --- | --- | --- | --- |
| BWALLS | 100 ms tap at 0.80 s | 1.00 s | 1.05 s |
| LIFTUP | 400 ms hold at 0.60 s | 0.80 s | 0.85 s |
| COUNT | None | — | All 1,196 matched |
| DMISSILE | None | — | All 1,196 matched |

- **BWALLS** showed one point at 1.90 s and again at 1.95 s. GAME OVER appeared at 2.65 s. Revision 39 requested another shot at 2.80 s. I replayed that turn with four copies of the preceding image. The reply changed to skip. A screen change was enough to trigger the last shot.
- **LIFTUP** showed GAME OVER at 9.05 s for revision 38 and 14.45 s for revision 39. The extra 5.4 seconds earned zero points.
- **COUNT** showed one matching symbol. The board first appeared at 0.50 s and stayed identical for 79 frames. The player wanted two changes by 1.00 s. The second came when the counter reached one at 4.45 s. The first decision with that picture came at 4.60 s. Both skipped it.
- **DMISSILE** said to press and release Space to start, then gave the gesture “Tap to launch.” I changed only “Launch” to “Fire” in a replay of the opening request. Revision 39 immediately requested a 100 ms tap.

The two edits above test single decisions. The scores and the film use the original inputs. [Revision 38 replay](replay-parent.json) · [Revision 39 replay and two edits](replay-candidate.json)

I checked 9,568 pictures, 2,392 replies and 2,384 receipts. The last reply of each minute has no following observation. The slowest recorded relay took 20.494 ms. For this comparison I required every reply to fit in one 200 ms interval. Kaggle lets later replies take effect at a later decision. All eight runs passed on the first attempt. I then fed all four games through one installed agent per revision in sequence. Both repeated every action. Revision 39 skipped all 45 turns with a running input.

## Did the small model predict the result of a press?

I tested the [previously trained models](../press-forecast/README.md) offline. Neither player used their predictions. All four games were outside the models’ original training and evaluation sets. Given four pictures and the current key state, each model predicts which regions will change in the 200 ms after delivery. One version also gets the proposed press duration.

There were two positions with the same history and different choices. In both, the model given the proposed action matched the predicted changes to the two real outcomes with lower error than swapping them. In BWALLS the tap caused more movement. In LIFTUP the hold caused less. Two examples tell us little about which move would score more.

Across 1,777 examples, only 311 had any change at this resolution. Giving each game equal weight, the model that saw the proposed action had **2.3% higher** mean squared error than the one that only saw the pictures and current key state. [Results](motion.json) · [Evaluator](motion.py)

| Prediction | Mean squared error |
| --- | ---: |
| No change | 0.008994 |
| Repeat recent motion | 0.007798 |
| Pictures and current key state | 0.007377 |
| Also supply the proposed action | 0.007544 |

## Rebuild the notebook

Use a full checkout of this repository and the [revision 38 setup](../single-opening/README.md#rebuild-both-notebooks) through the probe comparison. Keep that shell open for the same Python 3.12 environment, source tree, organizer kit, practice game cache and verified revision 38 notebook.

```sh
cd "$BENCH/round-entry/first-round"
R39="$OUT/r39/release"
BOOK39="$R39/sdcp-contest.ipynb"
PIN39=df927dd4b9903894655a0832031a6395e58adb7f7adb9a08dd045e8f33c1522b
"$PY" -I -B qualify.py "$BOOK38" "$SOURCE" "$KIT" "$BENCH" \
    "$OUT/support/installed" "$OUT/support/archive" first-round.patch "$OUT/r39" "$OUT/checks39"
cmp build.json "$R39/build.json"
cmp imports.json "$R39/imports.json"
cmp "$BOOK39" "$OUT/r39/copy/sdcp-contest.ipynb"
cmp "$BOOK39" "$OUT/checks39/normal.ipynb"
cmp checks/instructions-candidate.json "$OUT/checks39/instructions-candidate.json"
"$PY" -I -B test_play.py "$BENCH" "$KIT" "$R39" "$OUT/probe39.json" "$PIN39"
cmp probe.json "$OUT/probe39.json"
```

Three builds produced the same 758,633 bytes. The installer restored all 34 modules in both clean and stale directories. The player passed 1,112 installed tests, 230 regressions, 13 restart checks, a delayed road crossing and 77 road checks. The 144 timing cases and three earlier instruction decks matched the previous actions. The 96 first replies in the revision 38 wording study also matched. The 46 focused checks include edited histories for input failures, stillness and game resets. [Qualification](checks/qualification.json) · [Original openings and tests](probe.json)

## Reproduce the draw

I removed 40 previously used games. Among five remaining tap games and three hold games, the lowest SHA-256 of `commentID:game` in each group won the draw. Each group reused the same opening sentence as its rematch. Each game retained its own play instructions. This tests transfer to new games with familiar wording. The freeze uses the published qualification receipt, which includes machine-specific command durations. [Freeze comment](https://github.com/lucronn/sdcp/issues/399#issuecomment-8217689948) · [Draw comment](https://github.com/lucronn/sdcp/issues/399#issuecomment-8217694224) · [Inputs](freeze.json) · [Seeds and orders](registration.json)

```sh
PLAN="$OUT/plan39"
LOCK=47b7d67164210c62d51dbeb5344471720a8ae1329d0eed7809e7470478bcc557
DRAW=304326afaaef5ca4989b98f4d7fb88e547e3101402c9ecb7e4058b2b7b825f2e
panel() {
    mode=$1
    shift
    "$PY" -I -B panel.py "$mode" "$BENCH" "$KIT" "$SOURCE" "$CACHE" "$BOOK38" "$BOOK39" "$PLAN" "$@"
}
panel freeze
cmp freeze.json "$PLAN/freeze.json"
panel register "$LOCK" 8217689948
cmp registration.json "$PLAN/registration.json"
```

## Check the recordings

The referee reconstructs the original organizer requests from the archived JPEGs. It checks that the camera pictures match through delivery of the first different action. The game paints that picture just before applying the command. Each pair uses one starting seed and identical instructions. The local score is the best visible score or high score confirmed on two consecutive pictures by each checkpoint. The final observations before the checkpoints arrive at 29.8 s and 59.8 s. [Capture and verification](play.py) · [Referee](../one-key/regrade.py) · [Counter](../one-key/counter.py)

```sh
games() {
    mode=$1
    shift
    "$PY" -I -B play.py "$mode" "$BENCH" "$KIT" "$SOURCE" "$CACHE" "$BOOK38" "$BOOK39" "$PLAN" "$DRAW" "$@"
}
games check episodes
"$PY" -I -B replay.py "$BENCH" "$KIT" "$R38" parent > "$OUT/parent39.json"
"$PY" -I -B replay.py "$BENCH" "$KIT" "$R39" candidate > "$OUT/candidate39.json"
cmp replay-parent.json "$OUT/parent39.json"
cmp replay-candidate.json "$OUT/candidate39.json"
```

To make new recordings, use an empty directory. Live timing varies. A capture stops on a technical failure. Review its evidence and add `--retry-invalid` to the same capture command to keep the failed attempt and retry.

```sh
NEW="$OUT/episodes39"
for name in bwalls liftup count dmissile
do
    games capture "$NEW" "$name"
done
games summary "$NEW"
games check "$NEW"
```

## Render the video

The renderer uses the original cameras, the game's record of when Space was down, and the recorded replies. Each bright square marks a picture with at least three pixels whose brightness changed by at least 16 levels on a 160 × 100 grayscale image. It pauses for the first input and plays the action at half speed. [Renderer](film.py) · [Scene list and original picture hashes](film.json)

```sh
"$PY" -I -B film.py "$BENCH" "$OUT/after-the-tap.mp4" > "$OUT/film39.json"
```

## Repeat the motion test

I used Python 3.14.6 with NumPy 2.5.1, Pillow 12.3.0 and safetensors 0.8.0 for this separate offline test. The script checks the saved weights against the original reference outputs before measuring these four games. Small floating point differences are possible on other machines.

```sh
VECLIB_MAXIMUM_THREADS=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 \
    python3 -I -B motion.py > "$OUT/motion39.json"
```
