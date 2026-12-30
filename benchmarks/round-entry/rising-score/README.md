# I taught SDCP when to leave Space alone

In one minute of ROLFRG the original player scored **146**. A single tap to start scored **276**. My experiment tried waiting on its first life and a tap every second on its second life. It reached **460**. [Slow side-by-side replay](../../../media/practice-demos/rising-score/one-two-three.mp4) · [Scores, decisions and timings](experiment.json) · [Player code](rising.patch)

## What SDCP could see

The practice SDK returns four pictures every 0.2 seconds. Revision 29 looked for two zeros in a row to recognize a new life. ROLFRG showed **0, 1, 2, 3**. The player could read the score and still missed all nine starts. [Original pictures and readings](../score-feedback/starts.json)

I changed the player to check for movement after a confirmed starting press. With zero visible at delivery and in the first picture afterwards, three increasing readings alongside three moving pictures tell it how that game's score starts. If the steps are equal, it leaves Space up for the first life. It tries another timing after the game stops.

On a retry the player looks for the same three readings after a zero or a clear drop from the old score. It still accepts two fresh zeros. To credit any score the player needs to read the whole number twice in a row. A new game clears what it learned.

I held the movement and receipt fixed in a test. With **0, 2, 4, 6** the player waited. Changing just the 4 to a 5 made it tap. [Counter test and failure cases](test_rising.py)

## What happened in ROLFRG

| Game time | Evidence |
|---|---|
| 1.20 s | On decision six, revision 29 asked for a 100 ms press. The experiment waited. |
| 1.50 s | The first 29 pictures matched. On picture 30 the yellow square went left in one game and right in the other. |
| 14.30 s | Two consecutive pictures confirmed 276. Starting once and waiting gave the same result. |
| 15.40 s | The new player asked to start again. The single-tap control stayed put. Their first 313 pictures matched. |
| 15.65–15.80 s | The score read 276, 1, 2, 3. The new player recognized its second life. |
| 29.50 s | One tap a second had taken the score to 277. |
| 38.65–38.70 s | Both pictures showed 460. |

Later attempts earned 121 and 77. The last one ended without a confirmed score. Revision 29 made 73 taps, the experiment 52. This is one familiar seed. The 460 measures the whole run, including when SDCP restarted and what it did next. [Live capture](recordings/rolfrg/capture.json) · [Earlier players on this seed](../score-feedback/games/rolfrg/result.json)

## Did it recognize the old starts?

I replayed the old timings first, forcing the same choices so I could compare the same pictures. I aimed to recognize both rising starts on TILTED and at least eight of nine on ROLFRG.

- TILTED got **2 of 2**. The score began with 6, 13, 18 both times. The new reader confirmed 93 and 99.
- ROLFRG got **8 of 9**. After the sixth start one digit was unreadable. Seven attempts got a confirmed score. The ninth had a valid start and ended before the reader saw a peak twice.
- ZARTAN got **1 of 1**. Its first three increases were 7, 13, 18. The confirmed peak was 72.

Then I let the notebook choose every move. On eight games all 299 decisions matched revision 29. I used those recordings for their scores. I played ROLFRG again through the practice SDK because the new player made a different choice. The judge checked all 2,691 replies against the restored pictures. [Comparison program](experiment.py) · [Per-life results](experiment.json)

## Nine familiar games

I used six development games and the three tap games from the completed draw. I built this experiment on a copy of revision 29. The [gray tile experiment](../tap-response/README.md) uses a different copy. The [registered draw](../score-feedback/summary.json) uses the original player.

Each score is the best complete number in the same counter on two consecutive pictures through **30 seconds → 60 seconds**. Each cutoff uses the last complete packet, at 29.8 and 59.8 seconds. The last column is the longest reply during the recorded replay.

| Game | Revision 29 | New player | Replay maximum |
|---|---:|---:|---:|
| JUMP ON | 1 → 24 | 1 → 24 | 18.62 ms |
| ZARTAN | 72 → 72 | 72 → 72 | 4.914 ms |
| FORFOUR | 0 → 0 | 0 → 0 | 5.106 ms |
| DESCENT S | 90 → 90 | 90 → 90 | 3.828 ms |
| TEETER | 10 → 31 | 10 → 31 | 5.296 ms |
| FROOOOG | 4 → 4 | 4 → 4 | 3.655 ms |
| TILTED | 93 → 99 | 93 → 99 | 10.34 ms |
| TTFENCE | 2505 → 2584 | 2505 → 2584 | 3.797 ms |
| ROLFRG | 146 → 146 | 276 → 460 | 3.915 ms |

The goal was at least 276 on ROLFRG and no losses on the other eight games. The experiment won one and tied eight. Revision 29 showed 223 once at the end of ROLFRG. Both showed 2,754 once at the end of ZARTAN. The table uses the two-picture rule throughout.

The slowest live reply took 11.951 ms against a 200 ms limit. The one live run passed on the first try. During development my replay script imported a different file with the same name. I fixed the import and verified the existing recording. The rebuilt notebook reproduced all 2,691 commands. [Recording](recordings/rolfrg) · [Test results](rising-tests.json)

## Reproduce the experiment

Use Python 3.12 and the original practice SDK. Follow the [revision 29 build](../score-feedback/README.md#reproduce-the-rematches) through its first shell block. Keep that shell and change to this directory.

```sh
set -e
FIX="$OUT/rising"
python -I -B ../tap-response/build.py "$R29" "$SOURCE" "$KIT" ../.. "$FIX" --patch rising.patch
cmp build.json "$FIX/build.json"
cmp imports.json "$FIX/imports.json"
python -I -B ../one-key/restore.py ../.. "$SOURCE" "$FIX" "$R29" > "$OUT/rising-restore.json"
cmp restore.json "$OUT/rising-restore.json"
python -I -B test_rising.py "$FIX/modules" "$KIT" ../.. > "$OUT/rising-tests.json"
cmp rising-tests.json "$OUT/rising-tests.json"
python -I -B ../one-key/test_timing.py "$FIX/modules" "$KIT" "$OUT/rising-timing.json"
cmp timing-tests.json "$OUT/rising-timing.json"
python -I -B ../score-feedback/test_feedback.py "$FIX/modules" "$KIT" ../.. "$OUT/rising-feedback.json"
cmp feedback-tests.json "$OUT/rising-feedback.json"
python -I -B experiment.py ../.. "$KIT" "$SOURCE" "$CACHE" "$FIX" recordings --reference experiment.json > "$OUT/replayed-rise.json"
cmp experiment.json "$OUT/replayed-rise.json"
```

The build checks all 34 installed modules on clean and stale installations. I ran seven new tests, eleven timing tests and fifteen score tests. The verifier measures latency again, checks the 200 ms deadline and keeps the original replay times for file comparison. [Notebook manifest](build.json) · [Installation](restore.json) · [Timing tests](timing-tests.json) · [Score tests](feedback-tests.json)

I used [trial.py](trial.py) to record the game. ROLFRG and crisp-game-lib are by ABA Games. [Game source](https://github.com/abagames/crisp-game-lib-games/tree/cfb39d2f988feb5918eb83697145b5a35adabf58/docs) · [Game license](../one-key/LICENSE.txt) · [Runtime license](../one-key/runtime-LICENSE.txt)
