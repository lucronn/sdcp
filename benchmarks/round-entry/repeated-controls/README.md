# Five more ways to press Space

Revision 55 understood **25 of 30** new instructions. Revision 50 understood **20 of 30**. Both correctly skipped all 18 misleading instructions and kept every first-round-only instruction from granting a retry. All five gains came from lines outside the six assigned to live play. [Revision 50](held-parent.json) · [Revision 55](held-candidate.json)

![The six recorded screens and both sets of scores](comparison.png)

Both players tapped Space at the first decision in DIVARR, TWHOLS, PARKING and ROLLS. Both sat out RWHEEL and NOTTURN. Every action and picture matched across all six pairs. I needed at least two wins, so I kept **revision 50**. The verifier replayed 3,588 decisions and checked 3,576 follow-up receipts and 14,352 pictures. All twelve captures passed on the first try. [Side-by-side results](summary.json) · [Selection](outcome.json)

## What changed

A brief can tell the player to tap a key, then say “one more” after a loss. Revision 55 checks the first instruction for a single tap of the declared key. It can then resolve a reference to that tap in the same brief when the round ends. The gameplay controller comes from revision 50. [Reader changes](round-clauses.patch)

I tested the six earlier recordings twice with each player. First I used direct instructions. Then I substituted the previous study’s wording. In three games revision 50 skipped the opening tap and the replay stopped matching at the first decision. Revision 55 recovered all 299 actions in each of those games and kept the other three. These were replays on recorded frames. The live games above used new instructions and new boards. [Earlier instructions](earlier.json) · [Revision 50 replay](replay-parent.json) · [Revision 55 replay](replay-candidate.json)

## What it buys on Kaggle

The official sample openings matched the ranked copy on 596 of 596 pictures and actions with 592 follow-up receipts. I measured 168 points in Off Line, 9 in Blarglike, at least 29 seconds in Cavebots and $590 in Asteroid Capitalist. The public estimate is **0.1625**, the mean of the two scored submissions. There are twelve unobserved public games. The one chronological prediction missed by 0.003. [Sample readings](sample.json) · [Full calculation](estimate.json) · [Scoring method](../../public-calibration/README.md)

## How I checked the result

Both players received the same board, instructions, legend and clock in each pair. The first six independently written headings went to the six games in their registered order. Revision 50 went first in pairs 1, 3 and 5. The seed for each game is the CRC32 of `repeated-controls-8232743837:game`, using the numeric ID of the [public commitment](https://github.com/lucronn/sdcp/issues/399#issuecomment-8232743837). The games were familiar. The boards and wording were new. I compared points within each game after 60 seconds. The `original_points` field in the replay report is from a previous board and has no role in selection.

I counted each instruction once. It had to give the expected action, duration, permission to restart and timing plan in all six versions. Three showed the controls as labels and three wrote them out. The selection rule required at least 27 of the previous 30 positives, at least 25 of the new 30 and a gain over revision 50. It also required every negative to pass, zero unauthorized retries, two or more game wins and zero losses. [Frozen rules](freeze.json) · [Boards and order](registration.json) · [Mixed instructions](deck.json) · [Practice headings](heads.json)

An early draft missed “do the same” on a known instruction. I restored that case and rebuilt before the draw. The final notebook reproduced 9,568 decisions across 32 recorded games and 31 resets. Two patch builds and the ordinary installer produced the same notebook. All 27 qualification commands passed, including 1,112 installed tests, 230 regressions, 13 restart cases and 77 road checks. The reader also passed four button substitutions in both legend styles and 13 checks for missing evidence and conflicting instructions. [Qualification](checks/qualification.json) · [Replays](retained.json) · [Button checks](references.json)

## Reproduce the comparison

Use the Bash environment and offline kit from the [revision 50 rebuild](../monochrome/README.md#reproduce-the-comparison). Supply the same licensed practice cache in `CACHE`. The patch in this directory applies directly to revision 50. The build script requires its original filename. Choose a fresh output directory.

```bash
cd "$BENCH/round-entry/repeated-controls"
OUTPUT="$OUT/repeated-controls"
R55="$OUTPUT/build/release"
BOOK55="$R55/sdcp-contest.ipynb"
PIN55=66be6df76eb2407a12caa237cf90828847c9fbac0e6c910e495ef83fdde793f0
PIN50=d03f38df19800d5701bbc5cd02c866a086d209c88eee1f52b75441532a774ca9
R50="$(dirname "$BOOK50")"
mkdir -p "$OUTPUT"
"$PY" -I -B ../round-clauses/qualify.py "$BOOK50" "$SOURCE" "$KIT" "$BENCH" \
    "$OUT/support/installed" "$OUT/support/archive" round-clauses.patch "$OUTPUT/build" "$OUTPUT/checks"
cmp build.json "$R55/build.json"
cmp "$BOOK55" "$OUTPUT/build/copy/sdcp-contest.ipynb"
cmp "$BOOK55" "$OUTPUT/checks/normal.ipynb"
"$PY" -I -B ../round-clauses/history.py "$BENCH" "$KIT" "$R55" "$PIN55" > "$OUTPUT/retained.json"
"$PY" -I -B references.py "$BENCH" "$KIT" "$R55" "$PIN55" > "$OUTPUT/references.json"
"$PY" -I -B ../round-clauses/blind.py "$BENCH" "$KIT" "$R55" "$PIN55" ../round-clauses > "$OUTPUT/earlier.json"
for role in parent candidate
do
    release="$R50"
    pin="$PIN50"
    if [[ "$role" == candidate ]]
    then
        release="$R55"
        pin="$PIN55"
    fi
    "$PY" -I -B prior.py "$BENCH" "$KIT" "$CACHE" "$release" "$pin" > "$OUTPUT/replay-$role.json"
    "$PY" -I -B held.py "$BENCH" "$KIT" "$release" "$pin" . > "$OUTPUT/held-$role.json"
done
for name in retained references earlier replay-parent replay-candidate held-parent held-candidate
do
    cmp "$name.json" "$OUTPUT/$name.json" || exit 1
done
common=("$BENCH" "$KIT" "$SOURCE" "$CACHE" "$BOOK50" "$BOOK55" "$PIN55" 8232743837)
"$PY" -I -B study.py check "${common[@]}" .
"$PY" -I -B decision.py check .
"$PY" -I -B figure.py "$BENCH" . "$OUTPUT/comparison.png"
"$PY" -I -B ../../public-calibration/score.py estimate sample.json > "$OUTPUT/estimate.json"
cmp estimate.json "$OUTPUT/estimate.json"
```

## Run another pair on each board

A fresh recording gets new timings and hashes. Set `RETURNED` to the [returned notebook archive](https://github.com/lucronn/sdcp/releases/download/bar-redraw/mac-bar-returned.zip). The scheduling flags below match the Mac run. On Linux use an empty `launch` array.

```bash
launch=(/usr/bin/caffeinate -i /usr/sbin/taskpolicy -l 0 -t 0)
"${launch[@]}" "$PY" -B "$SOURCE/practice_notebook.py" "$BOOK55" "$OUTPUT/sample" --official "$KIT" \
    --games all --minutes .5 --practice-date 2026-12-23 --practice-seed-salt selected-entry-dec23 \
    --reuse-tool-catalog --hash-frames
"$PY" -B "$BENCH/unfamiliar-game-coverage/verify_stock.py" "$BENCH" "$RETURNED" \
    "$OUTPUT/sample" "$R55" "$OUTPUT/sample.json"
cp "$R55/build.json" heads.json deck.json "$OUTPUT/"
"$PY" -I -B decision.py freeze "$OUTPUT"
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
"$PY" -I -B decision.py decide "$OUTPUT"
"$PY" -I -B decision.py check "$OUTPUT"
```
