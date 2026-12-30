# The 0.6-second wait

In JUMP ON I went from **2 points to 24**. A timer that taps every 0.4 seconds got 21. This is a local practice test on six familiar games.

[Watch the slow comparison](../../../media/practice-demos/score-feedback/six-tenths.mp4) · [Measurements](rematches.json) · [The code change](feedback.patch)

## Which timing should I repeat?

I taught SDCP to repeat the timing that earned the most points. First it had to learn what a two looked like.

In JUMP ON both versions of SDCP tried the same three gaps between taps. I counted active time through the last picture with motion on each try.

| Gap between taps | Active time | Points |
|---:|---:|---:|
| 1.0 s | 14.65 s | 1 |
| 0.4 s | 8.65 s | 1 |
| 1.6 s | 10.75 s | 2 |

Revision 28 repeated the longest run. Revision 29 repeated the 1.6-second timing. At 39.20 seconds the old version sent a tap. The new one waited until 39.80 seconds. The game applied each tap four frames later, just after the pictures at 39.40 and 40.00. The first 800 pictures match. The first visible difference is at 40.05 seconds. Revision 29 reached 21 in that life and finished at **24**. Revision 28's best was **2**. A timer tapping every 0.4 seconds scored **21**. [Pictures, actions and timing](decision.json) · [Reconstruct the comparison](decision.py)

I replayed the original pictures with the new player. With score feedback, the first 195 replies matched the old ones. On reply 196, SDCP waited. Giving all timings equal points at the moment of selection brought back **all 299 original replies**. I also swapped just the score pixels in a test with identical game motion. The preference flipped. [Replay result](ablation.json) · [Intervention](ablation.py) · [Tests](test_feedback.py)

I used these six games during development. Each cell shows the highest confirmed points at **30 seconds → 60 seconds**. I ran the rebuilt version live and restored the [earlier recordings](../one-key/games) for the other six players. Revisions 8, #389 and 27 scored zero throughout this set.

| Game | One start | Timer | SDCP 28 | SDCP 29 |
|---|---:|---:|---:|---:|
| [JUMP ON](rematch/jumpon/result.json) | 0 → 0 | 0 → 21 | 1 → 2 | **1 → 24** |
| [ZARTAN](rematch/zartan/result.json) | 76 → 76 | 72 → 72 | 0 → 0 | **72 → 72** |
| [FORFOUR](rematch/forfour/result.json) | 0 → 0 | 0 → 0 | 0 → 0 | 0 → 0 |
| [DESCENT S](rematch/descents/result.json) | 43 → 43 | 90 → 90 | 0 → 0 | **90 → 90** |
| [TEETER](rematch/teeter/result.json) | 18 → 35 | 13 → 27 | 10 → 31 | 10 → 31 |
| [FROOOOG](rematch/froooog/result.json) | 0 → 0 | 5 → 5 | 3 → 4 | 4 → 4 |

At one minute SDCP beat its predecessor three times and tied three. Against the timer it won two, tied three and lost FROOOOG. One tap to start still beat it in ZARTAN and TEETER. Everyone got zero in FORFOUR. The slowest live response from revision 29 took 19.698 ms. [All seven players and both cutoffs](rematches.json) · [1,794 replies from the rebuilt notebook](repeat.json)

- ZARTAN asked for a hold twice in the same instruction. I fixed the way SDCP reads that instruction. The player started and used the same short taps as the timer. Their pictures match. The last picture shows 2,754 once. The two-picture rule gives both 72. Counting a single picture would reverse the comparison with one start. SDCP missed the repeated zero required to learn from this run.
- DESCENT S scored 90 on the short taps. The timer reached the same score. The longer holds SDCP tried afterwards scored zero.
- My first pass at filtering motion around the digits hid a falling object in TEETER. The score fell to 28. I limited the filter to the changing digits. The fix restored 31 points and matched all 1,196 pictures from revision 28. [Earlier failure](development/teeter/result.json) · [Recording](development/teeter/pictures.tar.xz)

## Reading the score

The practice SDK supplies the objective, controls, recent pictures and receipts for past commands. For high-score games the player looks for a stable zero near the left side of the header. It uses that zero to determine the digit height, width, ink and the patch to read. It needs two fresh zero readings after a restart and two matching readings for each new best. It keeps exploring other timings and uses active time to break ties. History resets when a new game starts. The separate judge reads both the current score and the high score. [Player changes](feedback.patch) · [Judge](../one-key/counter.py)

I checked the reader on 17 development recordings. It matched the judge on 9,324 of the 9,328 pictures the judge could read, declined four and got zero wrong. The judge left 404 pictures ungraded. The six rematches added 6,588 matches, 47 abstentions and 541 ungraded pictures. [Development readings](readings.json) · [Decisions and readings by game](repeat.json)

## Packaging checks

The two builds and the notebook rebuilt by the installed project matched byte for byte. The serialized notebook used 723,744 of 1,048,576 bytes. All 34 Python modules matched on a clean install and again over stale files. I checked the notebook that Kaggle returned on 120 recordings. [Private CPU checks](qualified.json) · [Local checks](qualification.json) · [Installation](restore.json)

- The installed suite passed 1,112 tests, followed by 230 regression tests, 718 earlier focused tests and 15 new ones. In the first run of an earlier launch test a reply took 230.01 ms against a 200 ms limit. I kept the failure and ran the same suite again. All eight tests passed. The slowest of 120 calls across five further runs took 73.97 ms. [First attempt and repeats](timing-retry.json)
- The notebook matched 6,109 earlier actions, 447 puzzle moves and all 596 starter turns, including the controls and pictures. Across 114 familiar recordings the notebook reproduced all 16,986 replies and kept the previous score of 745 out of 912. [Earlier streams](history.json) · [Puzzles](retention.json) · [Starters](stock-comparison.json) · [Familiar recordings](familiar.json)
- Changing instructions still exposes gaps. SDCP reproduced the full expected sequence in 78 of 96 wording tests. Recompressing the opening pictures changed six decisions across two of 54 cases. [Wording](audit.json) · [JPEG tests](stability.json)

The games and crisp-game-lib are by ABA Games. The earlier study pins the game source, browser runtime, licenses and eligibility test. [Game source](https://github.com/abagames/crisp-game-lib-games/tree/cfb39d2f988feb5918eb83697145b5a35adabf58/docs) · [Game license](../one-key/LICENSE.txt) · [Runtime license](../one-key/runtime-LICENSE.txt)

## Reproduce the rematches

Follow the [previous build](../one-key/README.md#rebuild-and-replay) through its first shell block. Use the same shell, Python 3.12 and the original practice SDK. Start these commands in this folder. These checks restore the recordings, start the SDK server with the exact local notebook and compare the replies. The scorer uses the complete number on two consecutive pictures in the same counter. It reports the highest such reading through frames 596 and 1,196. Each 60-second game runs at 20 frames per second with a reply every four frames and a 200 ms limit.

```sh
set -e
R29="$OUT/r29/sdcp-contest.ipynb"
MODS="$OUT/r29/modules"
python -I -B build.py "$R28" "$SOURCE" "$KIT" ../.. "$OUT/r29"
python -I -B build.py "$R28" "$SOURCE" "$KIT" ../.. "$OUT/r29-copy"
cmp "$R29" "$OUT/r29-copy/sdcp-contest.ipynb"
cmp build.json "$OUT/r29/build.json"
python -I -B ../one-key/restore.py ../.. "$SOURCE" "$OUT/r29" "$R28" > "$OUT/restore29.json"
cmp restore.json "$OUT/restore29.json"
python -I -B qualify.py ../.. . "$OUT/checked29.json"
cmp qualification.json "$OUT/checked29.json"
python -I -B test_feedback.py "$MODS" "$KIT" ../.. "$OUT/test29.json"
cmp feedback-tests.json "$OUT/test29.json"
python -I -B readings.py "$MODS" "$KIT" ../.. "$CACHE" > "$OUT/readings.json"
cmp readings.json "$OUT/readings.json"
python -I -B rematch.py ../.. "$KIT" "$SOURCE" "$CACHE" "$R29" rematch
python -I -B repeat.py ../.. "$KIT" "$SOURCE" "$CACHE" "$MODS" "$R29" rematch > "$OUT/repeat.json"
cmp repeat.json "$OUT/repeat.json"
python -I -B ablation.py ../.. "$KIT" "$CACHE" "$MODS" rematch > "$OUT/ablation.json"
cmp ablation.json "$OUT/ablation.json"
python -I -B decision.py ../.. . > "$OUT/decision.json"
cmp decision.json "$OUT/decision.json"
python -I -B results.py ../.. . > "$OUT/rematches.json"
cmp rematches.json "$OUT/rematches.json"
```

Set `R19`, `R24`, `R25` and `R26` to the [older notebooks](../board-openings/README.md#reproduce-the-comparison) for the 114-camera check.

```sh
python -I -B familiar_replay.py . ../.. "$KIT" "$SOURCE" "$R19" "$R24" "$R25" "$R26" "$R27" "$R29" --release-only > "$OUT/familiar29.json"
cmp familiar.json "$OUT/familiar29.json"
```

## Check the Kaggle download

I ran the notebook privately on a Kaggle CPU with networking off. Kaggle returned all 34 source files byte for byte and built all eight native helpers. I replayed the downloaded notebook locally. It matched 447 puzzle moves, 16,986 replies on the 114 older recordings and all 1,794 on the familiar rematches. The CPU check produced the expected placeholder output. Only a ranked entry gets a leaderboard score. [Kaggle run](returned/hosted.json) · [File hashes](returned/files.json) · [Puzzles](returned/retention.json) · [Older recordings](returned/familiar.json) · [Rematches](returned/repeat.json)

Continue in the same shell. The preparation step reproduces the exact file downloaded from Kaggle, including how it stores the cell text. It checks the SHA-256 of each notebook. Keep the original notebooks under `$PREVIOUS`.

```sh
HOSTED="returned/hosted.json"
PREVIOUS="$BOOKS"
BOOKS="$OUT/players29"
python -I -B qualify.py ../.. . "$OUT/qualified29.json" --returned returned
cmp qualified.json "$OUT/qualified29.json"
python -I -B draw.py prepare ../.. "$PREVIOUS" "$R29" "$HOSTED" "$BOOKS"
python -I -B repeat.py ../.. "$KIT" "$SOURCE" "$CACHE" "$MODS" "$BOOKS/r29.ipynb" rematch --hosted "$HOSTED" > "$OUT/hosted-rematches.json"
cmp returned/repeat.json "$OUT/hosted-rematches.json"
python -I -B familiar_replay.py . ../.. "$KIT" "$SOURCE" "$R19" "$R24" "$R25" "$R26" "$R27" "$BOOKS/r29.ipynb" > "$OUT/hosted-familiar.json"
cmp returned/familiar.json "$OUT/hosted-familiar.json"
```
