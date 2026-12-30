# What counts as a brief press?

“Press Space briefly to start playing.” Revision 50 replied `skip` 299 times. Revision 56 pressed Space for 100 milliseconds on the first request. [Watch both openings at half speed](../../../media/practice-demos/short-press/a-brief-press.mp4) · [Frame numbers, actions and scores](film.json)

I kept **revision 50**. On 30 fresh instructions the new reader went from **16 to 24** correct. I had set the minimum at 25. Both players correctly skipped all 18 instructions that called for no action and neither retried without permission. [Selection result](outcome.json)

## What changed on screen

I ran each player for a minute on the same board with the same instructions. Two wins came on the exact instructions that stumped the previous player. One came on a new instruction. I deliberately included games where revision 50 had trouble starting, so the three wins measure recovery on these six boards. [Paired results](summary.json)

| Practice game | Instruction | Revision 50 | Revision 56 |
| --- | --- | ---: | ---: |
| DIVARR | New, previously skipped by 50 | 0 | **104** |
| TWHOLS | New, previously skipped by 50 | 0 | 0 |
| PARKING | New, understood by 50 | 40 | 40 |
| ROLLS | New, understood by 50 | 3 | 3 |
| RWHEEL | Previous miss | 0 | **5** |
| NOTTURN | Previous miss | 0 | **41** |

Each number is the best confirmed score I could read on screen during that minute. In NOTTURN the high-score counter showed 41 at 53.35 seconds. The reader couldn’t resolve 204 frames on DIVARR and 59 on NOTTURN. Neither run had an unconfirmed peak. Both players skipped every turn on TWHOLS. The instruction combined the first round and a retry in one sentence. [DIVARR](episodes/divarr/candidate.json) · [NOTTURN](episodes/notturn/candidate.json) · [TWHOLS](episodes/twhols/candidate.json)

I replayed all 3,588 decisions from 14,352 recorded frames. Every decision matched. The 3,576 available input receipts showed zero errors. The final input in each run has no following observation.

## Kaggle estimate

The four official sample openings matched on all 596 decisions and pictures. The low-confidence public estimate stays at **0.1625**, the mean of the two public scores, 0.164 and 0.161. The samples cover 30 seconds per game. Kaggle plays ten minutes and keeps 12 of the 16 public games hidden. The practice scores above get zero weight in the estimate. [Official sample comparison](sample.json) · [Estimate](estimate.json) · [Scoring method](../../public-calibration/README.md)

## How I assigned the games

I committed the player hashes, two fresh sets of instructions and the selection thresholds [before opening either file](https://github.com/lucronn/sdcp/issues/399#issuecomment-8233377977). Two independent writers supplied [12 headings](heads.json) and [36 mixed instructions](deck.json). There were 24 starts with retry permission, six starts without it and 18 instructions that should produce a skip. I checked each line against three labelled controls and three written versions. A line earned one match only if all six produced the expected action, duration, permission and timing plan. [Revision 50](held-parent.json) · [Revision 56](held-candidate.json)

I used revision 50 alone to choose the first four live instructions. In heading order followed by deck order, I took the first two retry lines it skipped on every version, then the first two it matched on every version. Any unfilled places went to the earliest remaining lines. That gave me a deliberate mix of failures and working controls. I used the two previous missed lines on RWHEEL and NOTTURN. These are familiar games on fresh boards. [Assignment code](study.py) · [Actual draw](registration.json)

Each board used the CRC32 of `short-press-8233377977:game`, with the lower-case game name. Revision 50 went first in odd-numbered pairs. The decision counts wins within each pair at 60 seconds. The older `original_points` field comes from different boards and plays no part in selection. I required both missed games to recover on frame four and win, at least one win with new wording, no losses and zero input errors. The independent instructions had to improve over revision 50 with at least 25/30 positives. I required 18/18 negatives and zero unauthorized retries. [Frozen rules](freeze.json) · [Decision code](decision.py)

## Before the draw

I changed how the player reads the gesture, the purpose of starting play and the shared action in a retry instruction. Each qualifier stays with its key. A hold, second key or wait condition can’t disappear as a side effect of shortening the sentence. The patch uses the revision 55 reader as its starting point and applies directly to revision 50. [Player change](round-clauses.patch)

I recovered the same 100 ms Space press and timing plan as the direct instruction on both original first frames. The candidate passed all 60 positives and 36 negative lines from the previous two studies. It passed 48 additional variations of short presses, 96 conflicts and four missing-frame or missing-tool checks. [First study](earlier.json) · [Second study and both missed openings](prior.json) · [Other key and input checks](references.json)

All 9,568 decisions across 32 recorded games matched revision 50. I checked 31 resets against fresh player instances. All 27 qualification commands passed, including 1,112 installed tests, 230 regressions, 13 restart tests and 77 road checks. I got identical notebook bytes from two patch builds and the ordinary installer. [Recorded games](retained.json) · [Build](build.json) · [Test evidence](checks/qualification.json)

## Reproduce the comparison

Use the Bash environment, kit and licensed practice cache from the [revision 50 build](../monochrome/README.md#reproduce-the-comparison). Keep the patch filename. Choose a fresh output directory. The player checks use Python 3.12, the film uses Pillow and FFmpeg with libx264.

```bash
cd "$BENCH/round-entry/short-press"
OUTPUT="$OUT/short-press"
R56="$OUTPUT/build/release"
BOOK56="$R56/sdcp-contest.ipynb"
PIN56=6d6b24023a8444def6aeebc4dc91957673583728175b8ee0b671ab4e857c1992
PIN50=d03f38df19800d5701bbc5cd02c866a086d209c88eee1f52b75441532a774ca9
mkdir -p "$OUTPUT"
"$PY" -I -B ../round-clauses/qualify.py "$BOOK50" "$SOURCE" "$KIT" "$BENCH" \
    "$OUT/support/installed" "$OUT/support/archive" round-clauses.patch "$OUTPUT/build" "$OUTPUT/checks"
cmp build.json "$R56/build.json"
cmp "$BOOK56" "$OUTPUT/build/copy/sdcp-contest.ipynb"
cmp "$BOOK56" "$OUTPUT/checks/normal.ipynb"
trial=("$BENCH" "$KIT" "$R56" "$PIN56")
"$PY" -I -B ../round-clauses/history.py "${trial[@]}" > "$OUTPUT/retained.json"
"$PY" -I -B ../repeated-controls/references.py "${trial[@]}" > "$OUTPUT/references.json"
"$PY" -I -B ../round-clauses/blind.py "${trial[@]}" ../round-clauses > "$OUTPUT/earlier.json"
"$PY" -I -B prior.py "${trial[@]}" > "$OUTPUT/prior.json"
"$PY" -I -B ../repeated-controls/held.py "$BENCH" "$KIT" "$R50" "$PIN50" . > "$OUTPUT/held-parent.json"
"$PY" -I -B ../repeated-controls/held.py "${trial[@]}" . > "$OUTPUT/held-candidate.json"
for name in retained references earlier prior held-parent held-candidate
do
    cmp "$name.json" "$OUTPUT/$name.json" || exit 1
done
common=("$BENCH" "$KIT" "$SOURCE" "$CACHE" "$BOOK50" "$BOOK56" "$PIN56" 8233377977)
"$PY" -I -B study.py check "${common[@]}" .
"$PY" -I -B decision.py check "$BENCH" .
"$PY" -I -B ../../public-calibration/score.py estimate sample.json > "$OUTPUT/estimate.json"
cmp estimate.json "$OUTPUT/estimate.json"
"$PY" -I -B film.py "$BENCH" . "$OUTPUT/replay.mp4" > "$OUTPUT/film.json"
```

## Repeat the live comparison

Set `RETURNED` to the [returned Kaggle sample archive](https://github.com/lucronn/sdcp/releases/download/bar-redraw/mac-bar-returned.zip). I used the Mac scheduler below. For Linux use an empty launch array. A fresh run produces its own clock measurements and digests.

```bash
launch=(/usr/bin/caffeinate -i /usr/sbin/taskpolicy -l 0 -t 0)
"${launch[@]}" "$PY" -B "$SOURCE/practice_notebook.py" "$BOOK56" "$OUTPUT/sample" --official "$KIT" \
    --games all --minutes .5 --practice-date 2026-12-23 --practice-seed-salt selected-entry-dec23 \
    --reuse-tool-catalog --hash-frames
"$PY" -B "$BENCH/unfamiliar-game-coverage/verify_stock.py" "$BENCH" "$RETURNED" \
    "$OUTPUT/sample" "$R56" "$OUTPUT/sample.json"
cp "$R56/build.json" heads.json deck.json "$OUTPUT/"
"$PY" -I -B decision.py freeze "$BENCH" "$OUTPUT"
"$PY" -I -B study.py register "${common[@]}" "$OUTPUT"
for game in divarr twhols parking rolls rwheel notturn
do
    order=(parent candidate)
    case "$game" in twhols|rolls|notturn) order=(candidate parent) ;; esac
    for role in "${order[@]}"
    do
        arm=("${common[@]}" "$OUTPUT" --game "$game" --role "$role")
        "${launch[@]}" "$PY" -I -B study.py record "${arm[@]}" || exit 1
        "$PY" -I -B study.py pack "${arm[@]}" || exit 1
    done
done
"$PY" -I -B study.py summary "${common[@]}" "$OUTPUT"
"$PY" -I -B study.py check "${common[@]}" "$OUTPUT"
"$PY" -I -B decision.py decide "$BENCH" "$OUTPUT"
"$PY" -I -B decision.py check "$BENCH" "$OUTPUT"
```
