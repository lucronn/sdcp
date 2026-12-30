# A timer beat my AI, 29 to 8

MONJUM has one button. Hold Space to move back. Let go to jump. Revision 30 got six points with short taps, then decided to try something else. A timer tapping every 0.4 seconds stuck with it and got 29.

Revision 31 gives a short tap one more try when it sees points after the first tap. On the same game it reached **29**. I have built a fairly complicated way to tie a timer.

[Watch the 112-second comparison](https://lucronn.github.io/sdcp/#replay-875c7ff3db4f3ca3) · [Download the video](../../../media/practice-demos/paired-controls/one-more-jump.mp4) · [Player changes](paired.patch) · [Test the decision](intervene.py)

## Did it read the score?

The practice SDK supplies the controls, objective, four new pictures every 0.2 seconds and the result of the previous command. SDCP finds the initial zero in the score area and reads that part of the picture during play. The current score and the high score have separate positions. The comparison uses the recorded pictures and key receipts. The judge reads the score independently.

At 7.85 and 7.90 seconds the top left showed six. I replaced every current score from frame 110 through 297 with the zero from frame 109. Then I put back one six, then both. Each changed picture matched the original pixel for pixel outside the 32 × 32 score area. All 74 earlier replies matched in every run.

| Digits left in the replay | Revision 30 at 15 seconds | Revision 31 at 15 seconds |
|---|---:|---:|
| Original pictures | 400 ms | 100 ms |
| All zeros | 400 ms | 400 ms |
| One six at 7.85 s | 400 ms | 400 ms |
| Both sixes at 7.85 and 7.90 s | 400 ms | 100 ms |

The repeat requires a high-score objective, one hold and one release on the same key, a fresh zero and a positive score seen twice after the first press ended. The player waits for the retry to arrive and the picture to move again. It can spend one extra attempt on the opening taps before trying another timing. In FROOOOG the current digits were obscured. The record of one point stayed visible on the right. Both versions chose 400 ms. [Digit tests and controls](intervene.json) · [Tests for failed input, unclear controls and restarts](test_policy.py)

## Twelve familiar games

The new timing rules affected two games. Against the timer, revision 31 won six, tied five and lost one. The timer still won FROOOOG by one point. Every score below is the highest full number visible on two consecutive pictures in the same counter. Times in the replay refer to the game clock.

| Game | 30 s, old → new | 60 s, old → new | Timer at 60 s |
|---|---:|---:|---:|
| [MONJUM](recordings/monjum/capture.json) | 7 → 7 | 8 → **29** | 29 |
| [FLOATER](recordings/floater/capture.json) | 139 → **145** | 139 → **145** | 145 |

- MONJUM applied both commands after the picture at 15.20 seconds. The new player released Space at 15.30 seconds. The old one held it until 15.60 seconds. Their pictures first differed at 15.40 seconds. Revision 31 reached 27 at 31.85 seconds and 29 at 41.40 seconds. [Earlier recording and timer](../score-feedback/games/monjum/result.json)
- FLOATER offers a jump and a hold to fly. Movement began as the score went 0, 3, 7, 10. Revision 31 tried the quicker taps at 0.60 seconds and reached 145 at 6.90 seconds. A constant increase such as 0, 2, 4, 6 still gets a first attempt with the key up. [Earlier recording](../combined/recordings/floater/capture.json) · [Timer](../score-feedback/games/floater/result.json)

I ran a fresh SDK minute for each changed game. For the other ten I reused a recording only after the new notebook made the same 299 moves. The original MONJUM recording comes from revision 29. Revision 30 matched every action in it. Across the twelve games I verified **3,588 replies, 3,576 receipts and 14,352 pictures**. The last command in each minute has no later observation for a receipt. The slowest reply in the recorded replay took 9.628 ms within the test’s 200 ms decision interval. [Revision 30](../combined/panel.json) · [Revision 31](familiar.json)

## Four first attempts

I published the hashes and the win condition before revealing the names. Then I posted the games, seeds, controls and order before play. I included all four unused games in the pinned pool that offered a hold with a release, or a hold with a tap or press and the word “jump”, “leap” or “hop”. Each player got one minute on the same seed. The first to play rotated after each game. [Commitment](https://github.com/lucronn/sdcp/issues/399#issuecomment-8210320189) · [Registration](https://github.com/lucronn/sdcp/issues/399#issuecomment-8210324925) · [Frozen inputs](transfer/freeze.json) · [Games and seeds](transfer/registration.json)

The target was one win and zero losses against revision 30. **All four tied.** Each cell gives the score at 30 seconds and then at 60 seconds. #389 was the latest player I submitted to Kaggle.

| Game | Revision 30 | Revision 31 | #389 | Timer |
|---|---:|---:|---:|---:|
| [AERIALBAR](transfer/games/aerialbar/result.json) | 0 → 0 | 0 → 0 | 0 → 0 | 0 → 0 |
| [MORTAR](transfer/games/mortar/result.json) | 0 → 14 | 0 → 14 | 0 → 0 | 0 → 14 |
| [PIZZAARROW](transfer/games/pizzaarrow/result.json) | 0 → 0 | 0 → 0 | 0 → 0 | 459 → 511 |
| [THROWM](transfer/games/throwm/result.json) | 2 → 31 | 2 → 31 | 0 → 0 | 2 → 31 |

The extra try changed the timing in MORTAR at 42 seconds and THROWM at 54 seconds. Both games had already reached their best scores at 37 and 52.6 seconds respectively. In AERIALBAR the controls said “Hold to fly”. All 63 presses lasted 100 ms. In PIZZAARROW the player skipped all 299 turns. I tested a [later repair](../release-label/README.md) after recording the four results.

I verified all 16 runs from the stored pictures and the original command receipts. All **4,784 replies** matched on replay. I checked that the displayed pictures agreed through delivery of the first different input. The slowest original reply took 16.376 ms and the slowest recorded replay reply took 11.43 ms. A separate run traced the timing choices and checked that the actions still matched. [Full results](transfer/summary.json) · [Recordings and replays](transfer/games/) · [Verification code](transfer.py)

## Package checks

The notebook rebuilt byte for byte twice. I installed all 34 files into an empty working directory, then installed over an earlier player and checked the hashes again. The installed suite passed 1,112 tests and the regression suite passed 230. The 53 control tests include eight new cases for the paired controls. [Build](build.json) · [Imports](imports.json) · [Install](restore.json) · [Installed tests](tests.json) · [Regression tests](regressions.json) · [Control tests](tests/)

The same package matched all 16,986 decisions across 114 older recordings and all 447 puzzle moves. These were local tests. The latest scored Kaggle entry was #389 at 0.161. The team best was 0.164. [Older cameras](older.json) · [Puzzles](retention.json) · [Ranked results](../../first-moves/leaderboard.json)

The practice games and crisp-game-lib are by ABA Games. [Game selection](../one-key/README.md) · [Game license](../one-key/LICENSE.txt) · [Runtime license](../one-key/runtime-LICENSE.txt)

## Rebuild revision 31

Use Python 3.12, the pinned practice SDK and a libjpeg-turbo build of `jpegtran` with `-drop` support. The [one-key setup](../one-key/README.md#rebuild-and-replay) prepares `BOOKS` with the ranked player and timer. Follow the first shell block in [revision 30](../combined/README.md#rebuild-both-players). Keep the same shell and use absolute paths for `KIT`, `SOURCE`, `CACHE`, `BOOKS`, `BUILD`, `R30` and `OUT`. Start in this folder.

```sh
set -e
CANDIDATE="$OUT/r31"
R31="$CANDIDATE/sdcp-contest.ipynb"
MODS="$CANDIDATE/modules"
PIN31="cf0156ab44feef663d4ce5d7fdcbcad71ebca372c1042f531f4353a16fb05ea3"
python -I -B ../tap-response/build.py "$R30" "$SOURCE" "$KIT" ../.. "$CANDIDATE" --base combined --patch paired.patch
python -I -B ../tap-response/build.py "$R30" "$SOURCE" "$KIT" ../.. "$OUT/r31-copy" --base combined --patch paired.patch
cmp "$R31" "$OUT/r31-copy/sdcp-contest.ipynb"
cmp build.json "$CANDIDATE/build.json"
cmp imports.json "$CANDIDATE/imports.json"
python -I -B ../one-key/restore.py ../.. "$SOURCE" "$CANDIDATE" "$R30" > "$OUT/restore31.json"
cmp restore.json "$OUT/restore31.json"
CHECKS31="$OUT/controls31"
mkdir -p "$CHECKS31"
python -I -B ../one-key/test_timing.py "$MODS" "$KIT" "$CHECKS31/timing.json"
python -I -B ../score-feedback/test_feedback.py "$MODS" "$KIT" ../.. "$CHECKS31/feedback.json"
python -I -B ../tap-response/test_turn.py "$MODS" "$KIT" ../.. > "$CHECKS31/turn.json"
python -I -B ../rising-score/test_rising.py "$MODS" "$KIT" ../.. > "$CHECKS31/rising.json"
python -I -B ../combined/test_movement.py "$MODS" "$KIT" ../.. > "$CHECKS31/movement.json"
python -I -B test_policy.py "$MODS" "$KIT" ../.. > "$CHECKS31/policy.json"
for check_name in timing feedback turn rising movement policy
do
    cmp "tests/$check_name.json" "$CHECKS31/$check_name.json"
done
python -I -B intervene.py ../.. "$KIT" "$SOURCE" "$CACHE" "$BUILD" "$CANDIDATE" > "$OUT/intervene.json"
cmp intervene.json "$OUT/intervene.json"
```

## Replay the recorded games

The replay server verifies the installed files and measures each response. The comparison checks the original and new timings against the deadline, then uses the published times for a byte comparison. Omit `--reference` on the familiar set to keep the new times.

```sh
python -I -B familiar.py ../.. "$KIT" "$SOURCE" "$CACHE" "$BUILD" "$CANDIDATE" recordings --reference familiar.json > "$OUT/familiar31.json"
cmp familiar.json "$OUT/familiar31.json"
LOCK31="f5d1ec8442bcc6edf5e3440b4694224c231822931d3fa500a307586e6435f9ec"
DRAW31="61ba7d5048d144a1ac08044d112c41fc90292f5a22d1654c3bacf572ae626c8e"
RUN31="$OUT/transfer31"
python -I -B transfer.py freeze ../.. "$KIT" "$SOURCE" "$CACHE" "$BUILD" "$CANDIDATE" "$BOOKS" "$RUN31"
cmp transfer/freeze.json "$RUN31/freeze.json"
python -I -B transfer.py register ../.. "$KIT" "$SOURCE" "$CACHE" "$BUILD" "$CANDIDATE" "$BOOKS" "$RUN31" "$LOCK31"
cmp transfer/registration.json "$RUN31/registration.json"
python -I -B transfer.py verify ../.. "$KIT" "$SOURCE" "$CACHE" "$BUILD" "$CANDIDATE" "$BOOKS" transfer "$DRAW31"
```

To play again from the start, use the original practice browser. Use a fresh output folder and keep the registration from the previous block. Each play command runs all four players in their registered order. A failed capture keeps its logs. Review the failure before using `--retry-invalid`. The first valid attempt counts.

```sh
python -I -B familiar.py ../.. "$KIT" "$SOURCE" "$CACHE" "$BUILD" "$CANDIDATE" "$OUT/new-recordings31" --play "$OUT/cameras31"
python -I -B familiar.py ../.. "$KIT" "$SOURCE" "$CACHE" "$BUILD" "$CANDIDATE" "$OUT/new-recordings31" > "$OUT/new-familiar31.json"
for game in aerialbar mortar pizzaarrow throwm
do
    python -I -B transfer.py play ../.. "$KIT" "$SOURCE" "$CACHE" "$BUILD" "$CANDIDATE" "$BOOKS" "$RUN31" "$DRAW31" "$game" --scratch "$OUT/new-cameras31"
done
python -I -B transfer.py verify ../.. "$KIT" "$SOURCE" "$CACHE" "$BUILD" "$CANDIDATE" "$BOOKS" "$RUN31" "$DRAW31" --record
```

To replay the older cameras, use the [earlier build instructions](../board-openings/README.md#reproduce-the-comparison) for `R19`, `R24`, `R25`, `R26` and `R27`. Run these checks in series. Puzzle timings vary.

```sh
python -I -B ../../visible-controls/retention.py ../.. "$KIT" "$R31" "$OUT/puzzles31.json"
python -I -B ../score-feedback/familiar_replay.py . ../.. "$KIT" "$SOURCE" "$R19" "$R24" "$R25" "$R26" "$R27" "$R31" --successor "$PIN31" --release-only > "$OUT/older31.json"
cmp older.json "$OUT/older31.json"
```
