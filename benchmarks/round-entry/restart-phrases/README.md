# I taught it to wait for the swing

AERIALBAR gives you one button. Tap to jump. Hold to fly. My player managed to press it 63 times for exactly zero points. It had tried six different gaps between taps and kept every press at a tenth of a second.

I let it try holding the button down for 0.4, 1.3 and 2.2 seconds. Still zero.

The first hold on each of those three trials came as the blue acrobat swung left. I changed one more thing. Before trying the longer press, SDCP could wait for the acrobat to swing back. **That scored 38.** I used this game to develop the change. Then I tested the same player on twelve games I’d held back.

[Watch the 112-second replay](https://lucronn.github.io/sdcp/#replay-ac59c46f68b3ab68) · [Download the video](../../../media/practice-demos/restart-phrases/watch-the-swing.mp4) · [Player changes](restart.patch)

## Same jump, 3.2 seconds later

I ran revision 33 twice on the same seed. One version has a single line changed to disable the wait. The first 388 pictures matched. The two players requested the same 400 ms press at different times. Their pictures first differed at 19.50 seconds.

| AERIALBAR | First long press requested | Best at 30 seconds | Best at 60 seconds |
|---|---:|---:|---:|
| Fixed timer | Only taps | 0 | 0 |
| Revision 32 | Only taps | 0 | 0 |
| Revision 33 with the wait disabled | 19.20 s | 0 | 0 |
| Revision 33 | 22.40 s | **38** | **38** |

The score appeared in the top left at 29.20 and 29.25 seconds. The judge requires two consecutive pictures to confirm it. The acrobat was dead by the second one. [First attempts](../paired-controls/transfer/games/aerialbar/result.json) · [Revision 32 replay](../release-label/comparison.json) · [Timing comparison](timing.json) · [Immediate press](no-wait/aerialbar/capture.json) · [Return swing](recordings/aerialbar/capture.json)

SDCP gets the objective, control instructions, four pictures every 0.2 seconds and the result of its last command. It uses two measurements here.

- **Did tapping work?** The game describes both a tap to jump and a hold. After two different tap rhythms, the player requires a clear zero throughout, a confirmed key release, visible motion and a restart before trying a longer press. It can test 0.4, 1.3 and 2.2 seconds on successive attempts.
- **Which way is the acrobat moving?** SDCP finds a small patch of color against each row’s background in a 224-pixel thumbnail. It starts 51% of the way across the playfield, travels left to 17%, then returns to 45%. Once it travels at least 12% of the width, SDCP waits for it to cover 70% of that distance on the way back. A lost track, too little movement or the five-second limit ends the wait.

### Did the score matter?

I changed one picture at six seconds. I copied a zero, a six and an empty patch from another recording. All three test images matched pixel for pixel outside the same 32 × 24 area. The first 101 replies matched. At **20.40 seconds** the original and the copied zero led to a wait. Both the six and the unreadable score led to a 100 ms tap. A missing reading breaks the run of zeros. [Pixel test](intervene.py) · [Measured positions and decisions](intervene.json)

### Can it read “play again”?

I replaced “Press Space to start or retry after game over.” with “Press Space to start, and again after dying.” from a Kaggle starter game. I used the same pictures and checked the actions up to the first difference. Revision 32 sent a valid opening tap on every game. With the starter wording, it omitted the default 100 ms duration on the first tap. That changed the text of the command. The first change to what the player actually did came later on all sixteen.

Revision 33 accepts a second press after a loss when the key and instruction are clear. It requires a supported play gesture and checks for other keys, commands and restrictions. The two phrasings produced the same **4,784 decisions** on the recorded trajectories. Across revisions, SDCP matched all **4,485 actions** on the other fifteen games. I ran a new minute for AERIALBAR. [Comparison and first differences](comparison.json) · [Control cases](test_restart.py)

## Twelve first attempts

I [froze the player and the test](https://github.com/lucronn/sdcp/issues/399#issuecomment-8211295405) before collecting new instructions. Three AI agents wrote four ways each to tell a player how to start and play again. One agent also wrote the registration code. I kept the four lines from each author in order and rotated through the three authors. The common button declaration, game controls and goal stayed the same. [Original wording and order](https://github.com/lucronn/sdcp/issues/399#issuecomment-8211305867) · [All twelve lines](phrases.json)

I excluded six development games and sixteen earlier draws from the 48 eligible one-button games. The freeze comment number selected six games from the 14 remaining tap games and six from the 12 hold games. Each game had a single seed. I rotated the five players and kept each first valid minute. [Selection code](freeze.py) · [Frozen inputs](transfer/freeze.json) · [Seeds, controls and order](transfer/registration.json)

The table shows the highest score confirmed within a minute for each game. **New** and **usual** use the same revision 33 player with the independently written instruction and the original one respectively. Revision 32, the last ranked player (build 389) and the timer also get the new instruction. The timer presses for 100 ms every 400 ms.

The new instructions cut the number of games with points from **10 to 5** for the same player. In each of the five lost games SDCP made zero presses. In DIVARR alone the original wording got 125 presses and 244 points. The first change came 0.20 seconds in, at the opening move. It also changed its first move on GPRESS, where both versions scored zero. On the other six games all 299 inputs matched.

The previous version and my last ranked player each scored on one game. Revision 33 beat each five times and tied seven. The timer scored on eleven games. SDCP beat it four times, tied twice and lost six.

| Game | New | Revision 32 | Ranked | Timer | Usual |
|---|---:|---:|---:|---:|---:|
| [DIVARR](transfer/games/divarr/result.json) | 0 | 0 | 0 | 220 | 244 |
| [BOARDING](transfer/games/boarding/result.json) | 118 | 0 | 0 | 118 | 118 |
| [TWHOLS](transfer/games/twhols/result.json) | 11 | 0 | 0 | 7 | 11 |
| [PARKING](transfer/games/parking/result.json) | 0 | 0 | 0 | 4 | 30 |
| [SURVIVOR](transfer/games/survivor/result.json) | 6 | 5 | 5 | 5 | 6 |
| [ROLLS](transfer/games/rolls/result.json) | 12 | 0 | 0 | 1 | 12 |
| [COLORROLL](transfer/games/colorroll/result.json) | 0 | 0 | 0 | 561 | 429 |
| [SCAFFOLD](transfer/games/scaffold/result.json) | 0 | 0 | 0 | 0 | 0 |
| [GPRESS](transfer/games/gpress/result.json) | 0 | 0 | 0 | 18 | 0 |
| [PINCLIMB](transfer/games/pinclimb/result.json) | 0 | 0 | 0 | 101 | 101 |
| [RWHEEL](transfer/games/rwheel/result.json) | 105 | 0 | 0 | 1 | 105 |
| [NOTTURN](transfer/games/notturn/result.json) | 0 | 0 | 0 | 3 | 3 |

SDCP fell one game short of the target of six games with points. It cleared the other targets of at least three wins and zero losses against revision 32 and at least two wins against the timer. [All 30- and 60-second results](transfer/summary.json) · [Checker](transfer.py)

The five silent runs led to a separate experiment. I fine-tuned a small model to read the controls and tested it on 48 new instructions. [Colab training and results](../control-reader/README.md)

### Checks and retries

The judge used two consecutive equal readings of the visible score or high score. For each pair of runs, the checker required matching pictures through delivery of the first different input. A press with the default 100 ms duration counted the same as an explicit 100 ms press. Each minute produced 299 decisions, 1,196 pictures and 298 receipts. The last decision has no subsequent packet. Across 60 minutes I verified **17,940 replies, 71,760 pictures and 17,880 receipts**. The longest live callback was 87.421 ms. The slowest replay took 22.041 ms. This comparison required every reply to arrive within one 200 ms decision interval. Kaggle allows up to 90 seconds per reply, and the game keeps moving while the agent thinks. [Organizer’s timing rules](https://www.kaggle.com/competitions/generalist-gaming-agent/data)

Two original-instruction runs reached the end with only 298 replies. PARKING lost the decision at frame 1,092 and RWHEEL lost frame 8. I retained the clock records and repeated each affected role on the same seed. The first complete runs scored 30 and 105 respectively. [PARKING receipts](transfer/games/parking/result.json) · [RWHEEL receipts](transfer/games/rwheel/result.json)

I also checked 114 earlier recordings and three puzzles. During parallel work, one earlier callback took 223.946 ms and one puzzle replay and validation took 219.881 ms. The first retry after capture stopped also exceeded the limit on a different recording at 264.903 ms. I reran all 114 with the numerical libraries limited to one thread, and ran the puzzles separately. The rebuilt notebook matched all **16,986** older actions and all **447** puzzle moves. The slowest times in those runs were 171.274 and 39.444 ms. The replay checks include fresh native builds, so binary hashes and measured times can vary. [Earlier actions](older.json) · [All three timing logs](tests/older-timings.json) · [Puzzle run during capture](tests/puzzles-proof.json) · [Isolated puzzle run](tests/puzzles-solo.json)

The notebook rebuilt byte for byte from revision 32 and the patch. I checked 34 modules both in a clean install and on top of the previous version. The installed suite passed 1,112 tests, the regressions passed 230 and the focused suites passed 782. The 13 restart tests include conflicting keys, incomplete instructions, missing digits, late or failed presses, stationary marks, a mirrored swing and an episode reset. The pilot failed four language examples before I corrected the parser. [Build](build.json) · [Installation check](restore.json) · [Installed tests](tests.json) · [Regressions](regressions.json) · [Earlier suites](tests/previous-suites.json) · [Focused checks](tests/) · [Revision 33](release-tests.json) · [Revision 32 control](base-tests.json)

The game collection and crisp-game-lib are by ABA Games. All twelve games use the same library, and I tried one seed apiece. Each game has its own scoring scale. The two ranked entries give a separate measure of contest performance. [Ranked scores](../../first-moves/leaderboard.json) · [Selection](../one-key/README.md) · [Game license](../one-key/LICENSE.txt) · [Runtime license](../one-key/runtime-LICENSE.txt)

## Rebuild revision 33

Use the [revision 32 instructions](../release-label/README.md#rebuild-and-replay) in the same shell. Keep the organizer’s practice SDK, Python 3.12, the original browser and libjpeg-turbo’s `jpegtran` with `-drop` support. Use absolute paths. The [one-key setup](../one-key/README.md#rebuild-and-replay) supplies `CACHE` and the two control notebooks in `BOOKS`. In this folder, `BUILD`, `CANDIDATE` and `NEXT` point to the revision 30, 31 and 32 build directories. `R32` points to the notebook in `NEXT`.

```sh
set -e
STUDY33="$OUT/r33"
R33="$STUDY33/sdcp-contest.ipynb"
PIN33=c81683654d1c15579ee4da5d97fe278567c49f8eb1f013a2d2bc00ad79938546
LOCK33=940ca0476f5051b1241b5f864342b7c2c29a7dc44a6187631b813c6bf02e5f16
DRAW33=00cfce393522c79f96351262ed5b33c0c4189196ad65c1582570b9a3f2b7add1
RUN33="$OUT/transfer33"
python -I -B ../tap-response/build.py "$R32" "$SOURCE" "$KIT" ../.. "$STUDY33" --base release-label --patch restart.patch
python -I -B ../tap-response/build.py "$R32" "$SOURCE" "$KIT" ../.. "$OUT/r33-copy" --base release-label --patch restart.patch
cmp "$R33" "$OUT/r33-copy/sdcp-contest.ipynb"
cmp build.json "$STUDY33/build.json"
cmp imports.json "$STUDY33/imports.json"
python -I -B ../one-key/restore.py ../.. "$SOURCE" "$STUDY33" "$R32" > "$OUT/restore33.json"
cmp restore.json "$OUT/restore33.json"
python -I -B test_restart.py "$NEXT/modules" "$KIT" ../.. --control > "$OUT/base33.json"
cmp base-tests.json "$OUT/base33.json"
python -I -B test_restart.py "$STUDY33/modules" "$KIT" ../.. > "$OUT/restart33.json"
cmp release-tests.json "$OUT/restart33.json"
```

### Recheck the recordings

The comparison programs check the new callback times and the stored ones before using the stored timings for byte comparison. The score edit runs separately from timed replay. `timing.py` builds the one-line control, checks every module against the candidate and replays that control on its own pictures.

```sh
python -I -B compare.py ../.. "$KIT" "$SOURCE" "$CACHE" "$BUILD" "$CANDIDATE" "$NEXT" "$STUDY33" recordings --reference comparison.json > "$OUT/comparison33.json"
cmp comparison.json "$OUT/comparison33.json"
python -I -B intervene.py ../.. "$KIT" "$SOURCE" "$CACHE" "$BUILD" "$CANDIDATE" "$NEXT" "$STUDY33" recordings > "$OUT/intervene33.json"
cmp intervene.json "$OUT/intervene33.json"
python -I -B timing.py ../.. "$KIT" "$SOURCE" "$CACHE" "$BUILD" "$CANDIDATE" "$NEXT" "$STUDY33" recordings "$OUT/immediate33" no-wait --reference timing.json > "$OUT/timing33.json"
cmp timing.json "$OUT/timing33.json"
python -I -B transfer.py freeze ../.. "$KIT" "$SOURCE" "$CACHE" "$BUILD" "$CANDIDATE" "$NEXT" "$STUDY33" "$BOOKS" "$RUN33"
cmp transfer/freeze.json "$RUN33/freeze.json"
python -I -B transfer.py register ../.. "$KIT" "$SOURCE" "$CACHE" "$BUILD" "$CANDIDATE" "$NEXT" "$STUDY33" "$BOOKS" "$RUN33" "$LOCK33" 8211295405 phrases.json
cmp transfer/registration.json "$RUN33/registration.json"
python -I -B transfer.py verify ../.. "$KIT" "$SOURCE" "$CACHE" "$BUILD" "$CANDIDATE" "$NEXT" "$STUDY33" "$BOOKS" transfer "$DRAW33"
```

For the earlier cameras, set `R19`, `R24`, `R25`, `R26` and `R27` using the [earlier build steps](../board-openings/README.md#reproduce-the-comparison). Run the timing checks one at a time. The puzzle report includes machine-dependent timings.

```sh
python -I -B ../../visible-controls/retention.py ../.. "$KIT" "$R33" "$OUT/puzzles33.json"
env VECLIB_MAXIMUM_THREADS=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python -I -B ../score-feedback/familiar_replay.py . ../.. "$KIT" "$SOURCE" "$R19" "$R24" "$R25" "$R26" "$R27" "$R33" --successor "$PIN33" --release-only > "$OUT/older33.json"
cmp older.json "$OUT/older33.json"
```

### Play again

Use the new registration folder from the previous block and fresh output folders. A new game produces its own callbacks, timestamps and camera records. For the twelve-game comparison, each command plays the five roles in the published order. The final check writes the replay receipts for this new run.

```sh
python -I -B compare.py ../.. "$KIT" "$SOURCE" "$CACHE" "$BUILD" "$CANDIDATE" "$NEXT" "$STUDY33" "$OUT/rematch33" --play "$OUT/rematch-camera33"
python -I -B compare.py ../.. "$KIT" "$SOURCE" "$CACHE" "$BUILD" "$CANDIDATE" "$NEXT" "$STUDY33" "$OUT/rematch33" > "$OUT/new-comparison33.json"
python -I -B timing.py ../.. "$KIT" "$SOURCE" "$CACHE" "$BUILD" "$CANDIDATE" "$NEXT" "$STUDY33" "$OUT/rematch33" "$OUT/immediate33" "$OUT/nowait33" --play "$OUT/nowait-camera33"
python -I -B timing.py ../.. "$KIT" "$SOURCE" "$CACHE" "$BUILD" "$CANDIDATE" "$NEXT" "$STUDY33" "$OUT/rematch33" "$OUT/immediate33" "$OUT/nowait33" > "$OUT/new-timing33.json"
for game in divarr boarding twhols parking survivor rolls colorroll scaffold gpress pinclimb rwheel notturn
do
    python -I -B transfer.py play ../.. "$KIT" "$SOURCE" "$CACHE" "$BUILD" "$CANDIDATE" "$NEXT" "$STUDY33" "$BOOKS" "$RUN33" "$DRAW33" "$game" --scratch "$OUT/transfer-camera33"
done
python -I -B transfer.py verify ../.. "$KIT" "$SOURCE" "$CACHE" "$BUILD" "$CANDIDATE" "$NEXT" "$STUDY33" "$BOOKS" "$RUN33" "$DRAW33" --record
```
