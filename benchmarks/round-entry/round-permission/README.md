# Why a retry changed the first round

At **0.60 seconds**, both players had exactly the same request. Revision 50 held Space for **400 ms**. Revision 57 held it for **100 ms**. The game was still on its first round. The instruction that changed the timing was about what to do after losing. [Watch both games at half speed](../../../media/practice-demos/round-permission/one-more-round.mp4) · [Frame and score measurements](film.json)

I kept **revision 50**. Revision 57 got one win, four ties and one loss. It also missed the independent instruction cutoff and scored no wins on fresh wording. [Decision](outcome.json)

## What happened on screen

| One-minute practice game | Controls | Revision 50 | Revision 57 |
| --- | --- | ---: | ---: |
| DIVARR | Fresh | 0 | 0 |
| TWHOLS | Previous missed start | 0 | **22** |
| PARKING | Fresh | 0 | 0 |
| ROLLS | Fresh | 3 | 3 |
| RWHEEL | Fresh | 0 | 0 |
| NOTTURN | Previous missed retry | **6** | 0 |

On TWHOLS the new player started on the first request and reached 22 at 57.85 seconds. The old player skipped 299 times. Both players sat out DIVARR and PARKING. On RWHEEL they both played and got zero. [All six pairs](summary.json)

Each score is the highest confirmed reading on that board. The reader missed 15 frames on the parent’s NOTTURN run. There were zero unconfirmed peaks. Across 12 minutes of play I checked 14,352 pictures and replayed all 3,588 decisions. All matched, with zero errors in 3,576 receipts. Each final decision has no following observation. [Parent score history](episodes/notturn/parent.json) · [Challenger score history](episodes/notturn/candidate.json)

## Why they moved differently

The NOTTURN brief said “A quick tap of Space starts the game. After a loss, another starts a new round.” Both players tapped Space for 100 ms at 0.20 seconds. At 0.60 seconds revision 50 was following its first-round plan. Revision 57 recognized a retry and used the timing it tries when it expects more chances. The first visible difference arrived at 1.00 second. [First different action](compare.json)

I replayed the same requests with both notebooks and changed only the start instruction, keeping the objective and gameplay controls fixed. Both notebooks picked **400 ms** with “Press Space to start” and **100 ms** with “Press Space to start or retry after game over.” With the explicit retry, both reproduced all 299 actions from the scoreless recording. The simple start matched 238 actions from the six-point run. At 47.80 seconds it tried another tap where the recorded player skipped. I stopped each comparison at the first different reply, since later pictures would depend on that reply. [Revision 50 replay](timing-parent.json) · [Revision 57 replay](timing-candidate.json) · [Replay code](timing.py)

The next test is to give both plans the same opening timing and let retry permission matter when the round ends. This run establishes why the first holds differed. It leaves the effect of that single hold on the final score open.

## How much carried over

| Player | Correct starts and retries | Correct skips | Unauthorized retries |
| --- | ---: | ---: | ---: |
| Revision 50 | 12/30 | 18/18 | 0 |
| Revision 56, checked afterward | 18/30 | 18/18 | 0 |
| Revision 57 | 19/30 | 18/18 | 0 |

I fixed all six previous misses. On new wording I gained just **one** correct instruction over revision 56. I needed 25. All eleven misses involved a retry. [New headings](heads.json) · [Mixed instructions](deck.json) · [Comparison with revision 56](transfer.json)

## How the test worked

I [registered the players and cutoff](https://github.com/lucronn/sdcp/issues/399#issuecomment-8233893625) before reading either file. Independent writers supplied [12 short headings](heads.json) and [36 mixed instructions](deck.json). Each positive needed the correct key, hold duration, launch permission and gameplay timing in all three labelled versions and all three written versions. A correct tap with the wrong retry policy counted as a miss. [Revision 50](held-parent.json) · [Revision 57](held-candidate.json)

The first grading command stopped before reading either panel. I had stored the grader's hash under its relative path and it expected the filename. [The adapter](grade.py) supplies the same hash under both names in a temporary copy. The original [registration](freeze.json) still hashes to `c974db38bace4593dc28e7e327b136f379e98adb4c189672de2c7949ba91f149`. I used the same [six-form grader](../round-clauses/blind.py) for the separate revision 56 comparison. [Comparison code](transfer.py) · [Every changed answer](transfer.json)

To test recovery, I picked the first two retry instructions revision 50 always skipped, followed by the first two it always got right, in heading order then deck order. Those four went to DIVARR, PARKING, ROLLS and RWHEEL. The other two pairs used [earlier instructions 5 and 2](../short-press/heads.json). TWHOLS had been idle on the first. Revision 50 and revision 56 had both allowed only one round on the second. These are familiar games on fresh boards. [Draw](registration.json) · [Assignment and replay](study.py)

Both players saw the same brief and board seed within each pair. I seeded each game with the CRC32 of `round-permission-8233893625:game` using the lowercase game name. I alternated the first player, starting with revision 50. I required at least 25/30 fresh positives, a gain over the parent, all 18 negatives, no false retries, a win on TWHOLS with a frame-four start, a win on fresh wording, no losses, clean inputs and complete replay. I also required all 299 NOTTURN decisions on the candidate recording to match the usual controls. [Decision code](decision.py) · [Second replay](compare.py)

## What changed in the notebook

I changed how the player assigns a single press to two different events. It can now recognize two alternatives that share a key, an implied repeat of an earlier tap, and a retry instruction written before the initial start. The player checks the objective for a required signal or an automatic start on both paths. The timing controller still picks the actual gameplay inputs. [Patch against revision 50](round-clauses.patch)

The three earlier panels gave 90/90 positives and 54/54 negatives. I also tried four different keys in two formats, covering 80 positive variations, 96 conflicting instructions, 96 objective restrictions and two missing-input cases. [First panel](earlier.json) · [Second panel](prior.json) · [Third panel and extra cases](scope.json) · [Checks](scope.py)

I reproduced the notebook bytes with two patch builds and the ordinary installer. All 27 qualification commands passed, including 1,112 installed tests, 230 regressions, 13 restart tests and 77 road checks. I replayed 9,568 decisions on 32 other recordings and checked 31 resets against fresh players. Every decision matched. [Build](build.json) · [Qualification](checks/qualification.json) · [Histories](retained.json) · [Controls](references.json)

## Public estimate

The four official 30-second openings matched the scored copy on 596 decisions and pictures. All 592 available receipts arrived with zero timeouts. The public estimate stays at **0.1625** with low confidence. It averages the two completed public results, 0.164 and 0.161. Twelve public games remain hidden. The six practice scores have zero weight in this estimate. [Sample comparison](sample.json) · [Forecast](estimate.json) · [Calibration](../../public-calibration/README.md)

## Reproduce the comparison

Use the Bash environment, kit and licensed practice cache from the [revision 50 build](../monochrome/README.md#reproduce-the-comparison). Keep the patch filename. Choose a fresh output directory. The player checks use Python 3.12. The film uses Pillow and FFmpeg with libx264.

```bash
cd "$BENCH/round-entry/round-permission"
OUTPUT="$OUT/round-permission"
R57="$OUTPUT/build/release"
BOOK57="$R57/sdcp-contest.ipynb"
PIN57=2c12c0f7bc73d7ff77667ac151473fc83951a39cb9a8752dc854af02d5e07ea7
PIN50=d03f38df19800d5701bbc5cd02c866a086d209c88eee1f52b75441532a774ca9
mkdir -p "$OUTPUT"
"$PY" -I -B ../round-clauses/qualify.py "$BOOK50" "$SOURCE" "$KIT" "$BENCH" \
    "$OUT/support/installed" "$OUT/support/archive" round-clauses.patch "$OUTPUT/build" "$OUTPUT/checks"
cmp build.json "$R57/build.json"
cmp "$BOOK57" "$OUTPUT/build/copy/sdcp-contest.ipynb"
cmp "$BOOK57" "$OUTPUT/checks/normal.ipynb"
trial=("$BENCH" "$KIT" "$R57" "$PIN57")
"$PY" -I -B ../round-clauses/history.py "${trial[@]}" > "$OUTPUT/retained.json"
"$PY" -I -B ../repeated-controls/references.py "${trial[@]}" > "$OUTPUT/references.json"
"$PY" -I -B ../round-clauses/blind.py "${trial[@]}" ../round-clauses > "$OUTPUT/earlier.json"
"$PY" -I -B ../short-press/prior.py "${trial[@]}" > "$OUTPUT/prior.json"
"$PY" -I -B scope.py "${trial[@]}" > "$OUTPUT/scope.json"
"$PY" -I -B compare.py "${trial[@]}" . > "$OUTPUT/compare.json"
"$PY" -I -B grade.py "$BENCH" "$KIT" "$R50" "$PIN50" . > "$OUTPUT/held-parent.json"
"$PY" -I -B grade.py "${trial[@]}" . > "$OUTPUT/held-candidate.json"
"$PY" -I -B timing.py "$BENCH" "$KIT" "$R50" . parent > "$OUTPUT/timing-parent.json"
"$PY" -I -B timing.py "$BENCH" "$KIT" "$R57" . candidate > "$OUTPUT/timing-candidate.json"
for name in timing-parent timing-candidate retained references earlier prior scope compare held-parent held-candidate
do
    cmp "$name.json" "$OUTPUT/$name.json" || exit 1
done
common=("$BENCH" "$KIT" "$SOURCE" "$CACHE" "$BOOK50" "$BOOK57" "$PIN57" 8233893625)
"$PY" -I -B study.py check "${common[@]}" .
"$PY" -I -B decision.py check "$BENCH" .
"$PY" -I -B ../../public-calibration/score.py estimate sample.json > "$OUTPUT/estimate.json"
cmp estimate.json "$OUTPUT/estimate.json"
"$PY" -I -B film.py "$BENCH" . "$OUTPUT/replay.mp4" > "$OUTPUT/film.json"
```

For the separate comparison with the previous reader, set `R56` to the release folder from the [revision 56 build](../short-press/README.md#reproduce-the-comparison). This measurement uses the published freeze.

```bash
cd "$BENCH/round-entry/round-permission"
"$PY" -I -B transfer.py "$BENCH" "$KIT" "$R56" . > "$OUTPUT/transfer.json"
cmp transfer.json "$OUTPUT/transfer.json"
```

## Repeat the live comparison

Set `RETURNED` to the [returned Kaggle sample archive](https://github.com/lucronn/sdcp/releases/download/bar-redraw/mac-bar-returned.zip). I used the Mac scheduler below. For Linux use an empty launch array. A fresh run produces its own clock measurements and digests.

```bash
launch=(/usr/bin/caffeinate -i /usr/sbin/taskpolicy -l 0 -t 0)
"${launch[@]}" "$PY" -B "$SOURCE/practice_notebook.py" "$BOOK57" "$OUTPUT/sample" --official "$KIT" \
    --games all --minutes .5 --practice-date 2026-12-23 --practice-seed-salt selected-entry-dec23 \
    --reuse-tool-catalog --hash-frames
"$PY" -B "$BENCH/unfamiliar-game-coverage/verify_stock.py" "$BENCH" "$RETURNED" \
    "$OUTPUT/sample" "$R57" "$OUTPUT/sample.json"
"$PY" -I -B ../../public-calibration/score.py estimate "$OUTPUT/sample.json" > "$OUTPUT/estimate.json"
cp "$R57/build.json" heads.json deck.json "$OUTPUT/"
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
"$PY" -I -B compare.py "${trial[@]}" "$OUTPUT" > "$OUTPUT/compare.json"
"$PY" -I -B decision.py decide "$BENCH" "$OUTPUT"
"$PY" -I -B decision.py check "$BENCH" "$OUTPUT"
```
