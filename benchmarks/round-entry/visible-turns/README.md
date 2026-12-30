# A fifth of a second earlier

Revision 58 made [the same 299 decisions](../steering-return/rhythm.json) on two different boards. It got 0 on one and 340 on the other. I taught revision 59 to look for a turn. It scored **15** on the first board and **0** on the second. So much for consistency.

[Watch the 28.5-second comparison](../../../media/practice-demos/visible-turns/seeing-the-turn.mp4) · [Check the frames and key states](film.json)

## What changed on screen

The same dark marker is moving toward a crossing. In 0.15 seconds the gap shrinks from 40 pixels to 32. The crossing goes left. So does the trail of bright dots.

The first 33 decisions match. At **6.80 seconds** revision 59 asks to hold Space for 400 ms. At 7.00 seconds the next picture confirms the key is down. That’s when revision 58 first asks for the same hold. At 8.30 seconds the two markers are 12 pixels apart horizontally. They finish the minute with different scores. There were 22 changed decisions in that minute, so the recording can’t tell me how many points the first turn earned. [Every changed decision](known-1/visual.json)

I measured 37 approaches in the older recordings. Over 400 ms, the median movement toward a crossing was 2 pixels with Space held and half a pixel with it released, measured on a 320-pixel-wide image. That observation prompted a test. The player checks two pictures for the same approaching crossing and nearby bright marks. It can request a turn early or let one go by. The timing still has to fit the current key state and the next delivery window. [Travel measurements](travel.json) · [Player patch](opening-timing.patch) · [Replay and adverse cases](replay.json)

## Four familiar boards

Each number is the highest confirmed score in one minute of NOTTURN. I reused the exact seeds and instructions from the earlier runs. Revisions 50 and 58 come from the [archived comparison](../steering-return/outcome.json).

| Board | Selected 50 | Previous 58 | Trial 59 | Changed decisions |
| --- | ---: | ---: | ---: | ---: |
| [1](known-1/summary.json) | 13 | 0 | 15 | [22](known-1/visual.json) |
| [2](known-2/summary.json) | 112 | 340 | 0 | [14](known-2/visual.json) |
| [3](known-3/summary.json) | 10 | 96 | 110 | [15](known-3/visual.json) |
| [4](known-4/summary.json) | 15 | 0 | 0 | [12](known-4/visual.json) |

The first two boards now produce different sequences. Only one of the two earlier zeroes recovered. Revision 50 scored on every board, so either zero disqualified the challenger under the [rules I posted before play](https://github.com/lucronn/sdcp/issues/399#issuecomment-8235250826). The last column counts decisions where removing the visual adjustment on the same observation changes the reply. [Replay code](replay.py)

## Six fresh comparisons

Each pair used the same seed, instructions and one-minute clock. I alternated which player went first. Scores show the best confirmed reading up to each checkpoint.

| Game and seed draw | 50 at 30 s | 59 at 30 s | 50 at 60 s | 59 at 60 s | Changed decisions |
| --- | ---: | ---: | ---: | ---: | ---: |
| [PARKING 1](fresh-1/summary.json) | 0 | 71 | 10 | 71 | [0](fresh-1/visual.json) |
| [NOTTURN 1](fresh-1/summary.json) | 0 | 0 | 26 | 0 | [23](fresh-1/visual.json) |
| [PARKING 2](fresh-2/summary.json) | 6 | 31 | 263 | 31 | [0](fresh-2/visual.json) |
| [NOTTURN 2](fresh-2/summary.json) | 7 | 15 | 243 | 154 | [28](fresh-2/visual.json) |
| [PARKING 3](fresh-3/summary.json) | 3 | 20 | 20 | 20 | [0](fresh-3/visual.json) |
| [NOTTURN 3](fresh-3/summary.json) | 10 | 18 | 10 | 27 | [24](fresh-3/visual.json) |

On the fresh seeds the new visual check changed 75 replies in NOTTURN and 0 in PARKING. The full player also carries the launch and restart timing from [revision 58](../steering-return/README.md).

At **30 seconds** revision 59 led five pairs and tied one. At **60 seconds** it had two wins, three losses and one tie. On PARKING 2, a 31–6 lead turned into a 31–263 loss. On NOTTURN 3, nine changed decisions arrived before the 27-point peak. The player needed two more wins than losses and had to keep every positive board above zero. **Revision 50 stays selected.** [Frozen rules](freeze.json) · [Decision](outcome.json) · [Scoring code](decision.py)

I verified 16 one-minute recordings, including 19,136 pictures and 4,768 input receipts. All 4,784 replies matched replay. All 16 practice recordings passed on the first attempt. The score reader marked 485 pictures unreadable and recorded zero unconfirmed peaks.

## Competition checks

All 27 qualification commands passed, including 1,112 installed tests, 230 regressions and 13 restart checks. I ran out of temporary disk space on the first replay. After clearing duplicate screenshots, one player handled 31 resets across 32 recorded games. All 9,568 replies matched fresh instances and revision 50. [Build checks](checks/qualification.json) · [Reset evidence](retained.json)

The four 30-second sample games missed 26 decision windows on the [first run](sample1-result.json) and two on the [second](sample2-result.json). Running them on their own produced all 596 decisions and 592 receipts. The slowest reply took 21.8 ms. All four openings matched the comparison notebook. [Accepted sample run](sample.json)

## Ranked entry

I submitted **revision 50** on December 30 at 21:36 UTC. Kaggle accepted entry **60736555**. I matched the 36 cells and 34 source files returned by Kaggle against the selected build. The receipt captures the pending state. The pre-submission estimate of **0.1625** is the mean of two public scores, 0.164 and 0.161. Both builds opened the four sample games the same way, so confidence is low. [Submission receipt](submission-r50.json) · [Selected player](../monochrome/summary.json) · [Revision 50 estimate](../../public-calibration/r50.json) · [Revision 59 estimate](estimate.json)

## Reproduce the comparison

Use Bash and the [revision 50 rebuild environment](../monochrome/README.md#reproduce-the-comparison). Keep the installed Python, the competition kit, the licensed practice cache, the extracted source and revision 50. Use the patch in this folder to rebuild revision 59.

```bash
cd "$BENCH/round-entry/visible-turns"
OUTPUT="$OUT/visible-turns"
R59="$OUTPUT/build/release"
BOOK59="$R59/sdcp-contest.ipynb"
PIN59=2de6925166c1d304edd29da011938f5493c6789a193c8377e63ca624f0b4090d
mkdir -p "$OUTPUT"
"$PY" -I -B ../opening-timing/qualify.py "$BOOK50" "$SOURCE" "$KIT" "$BENCH" \
    "$OUT/support/installed" "$OUT/support/archive" "$PWD/opening-timing.patch" "$OUTPUT/build" "$OUTPUT/checks"
cmp build.json "$R59/build.json"
cmp imports.json "$R59/imports.json"
cmp "$BOOK59" "$OUTPUT/build/copy/sdcp-contest.ipynb"
cmp "$BOOK59" "$OUTPUT/checks/normal.ipynb"
player=("$BENCH" "$KIT" "$R59" "$PIN59")
"$PY" -I -B replay.py "${player[@]}" > "$OUTPUT/replay.json"
cmp replay.json "$OUTPUT/replay.json"
"$PY" -I -B travel.py "${player[@]}" > "$OUTPUT/travel.json"
cmp travel.json "$OUTPUT/travel.json"
"$PY" -I -B ../round-clauses/history.py "${player[@]}" > "$OUTPUT/retained.json"
cmp retained.json "$OUTPUT/retained.json"
```

Regrade the archived cameras, check the visual decisions on the recorded pictures, then reproduce the selection and score estimate. The movie uses FFmpeg, Pillow and the published font.

```bash
pair=("$BENCH" "$KIT" "$SOURCE" "$CACHE" "$BOOK50" "$BOOK59" "$PIN59" 8235250826)
"$PY" -I -B decision.py freeze "$BENCH" . > "$OUTPUT/freeze.json"
cmp freeze.json "$OUTPUT/freeze.json"
for cohort in known-{1..4} fresh-{1..3}
do
    "$PY" -I -B study.py check "${pair[@]}" . "$cohort"
    "$PY" -I -B replay.py "${player[@]}" --cohort "$cohort" > "$OUTPUT/$cohort.json"
    cmp "$cohort/visual.json" "$OUTPUT/$cohort.json"
done
"$PY" -I -B decision.py decide "$BENCH" . --comment 8235250826 > "$OUTPUT/outcome.json"
cmp outcome.json "$OUTPUT/outcome.json"
"$PY" -I -B ../../public-calibration/score.py estimate sample.json > "$OUTPUT/estimate.json"
cmp estimate.json "$OUTPUT/estimate.json"
"$PY" -I -B film.py "$BENCH" . "$OUTPUT/seeing-the-turn.mp4" > "$OUTPUT/film.json"
```

For a fresh capture use a new folder with a copy of [freeze.json](freeze.json). Replace `check` with `register` and the dot after the pair arguments with the new folder. For each game in its registration, run `record` then `pack` with `--game NAME --role ROLE` for each role in the listed order. Run `summary` for that cohort and use its full path with `replay.py --cohort`. Timings and capture hashes depend on the host.
