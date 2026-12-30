# I saved two moves and spent them upstairs

In Blarglike, the best number I could read on screen was **221**. The player had collected 17 nutrients and reached floor 13. It had one unit of charge left.

On two attempts the player walked up one square and came straight back. Then it did it again. The stairs were one square to the left.

![Two copies of the same game picture with the chosen destinations and the resulting battery counters](comparison.png)

## What changed

I let the retry planner take the stairs when it could see the player return to the same square, two charges spent, no food gained and no pickup next to either square. It also checks the four action receipts, the reserve needed for the next room and the move it was about to repeat. The first draft missed this case because I treated the battery planner's approval of a route as a requirement to follow it. [Patch](return.patch) · [Recorded rules and notebook hashes](https://github.com/lucronn/sdcp/issues/400)

The two players made the same first 1,733 requests. On picture 1,734 they saw the same board and chose different directions. The images first changed two decisions later.

| Attempt | Revision 50 arrived on floor 12 | Trial arrived | Battery on arrival |
| --- | ---: | ---: | ---: |
| 4 | 348.0 s | 347.2 s | 17 → 19 |
| 5 | 482.2 s | 481.4 s | 17 → 19 |

On attempt five, the trial spent the extra two moves going up and back on floor 12. At 485.4 seconds both players were on square 366 with 15 charge and 17 nutrients. At 493.4 seconds they displayed the same 221-point frame. The JPEG hashes match. [Parent image](records/parent/peak.jpg) · [Trial image](records/initial/peak.jpg) · [Replayed decisions](selection.json)

## What counted

Revision 50 played all 2,999 turns. I replayed each of them from the recorded game pictures and verified all 2,998 following receipts. Its peak of 221 gives **0.2442** for this practice game using the organizer's floor of 1 and reference of 902. The local gateway wrote a null score and a placeholder zero. [Parent](parent.json) · [Scoring references](../practice-score-references/organizer.json)

The first trial delivered 2,995 turns. Its first missing picture was due at 508.8 seconds, after the identical peak. The two shortcuts above fall inside the first 2,543 consecutive decisions. All six displayed attempt peaks matched. The retry delivered 2,965 turns, missed 34 and reached 187. Its first gap was at 53.6 seconds. The other three full samples also missed turns, as did the Asteroid Capitalist retry and three of four short checks. [Initial trial](initial.json) · [Retry](retry.json) · [First four full games](first-attempts.json) · [Other timing failures](additional-gaps.json)

Both maze trials missed the full-clock requirement. I kept **revision 50** and stopped before the four additional layouts. The [registered selection rule](freeze.json) required a complete run and a higher peak before those games.

## What this says about Kaggle

I added a check for the installed files, game status, input timeouts and every receipt behind a practice measurement. I ran it on both complete four-game panels from the scoring work. **23,992 decisions** and **23,984 receipts** passed. I also tested nine changes to otherwise valid records, including a failed input, a missing picture and a timeout. All nine were rejected. [Ranked notebook](ranked-check.json) · [Revision 52](challenger-check.json) · [Audit tests](test_audit.py)

The estimate for revision 50 is still **0.1625**, the mean of two actual public submissions, 0.164 and 0.161. Confidence is low. The four practice games account for a quarter of the public split, and their combined local contribution exceeds the ranked result even under the lower of the two cash readings. Both interrupted trials are excluded. [Calibration](../public-calibration/README.md) · [Selected estimate](../public-calibration/r50.json)

## Build checks

Two patch builds and a regular rebuild produced the same notebook. The 27 successful commands included 1,112 installed tests, 230 regressions, 13 restart checks and 77 road checks. Four of 69 controlled decisions took the earlier stair. The other 65 matched. [Qualification](checks/qualification.json) · [Parent cases](parent-final-unit.json) · [Trial cases](trial-final-unit.json)

## Recheck the scoring

Run these commands from this directory in a checkout of the public repository with Python 3.12 or later. The selection check recomputes dates, record counts, frame gaps, receipt validity, local peaks, the two stair decisions and the later reversal. It requires the scorer to reject both interrupted games and reproduce the selected notebook’s estimate.

```bash
BENCH="$(cd .. && pwd)"
python3 -I -B test_audit.py
python3 -I -B compare.py "$BENCH" . | cmp - selection.json
python3 -I -B ../public-calibration/score.py estimate ../round-entry/monochrome/sample.json \
    | cmp - ../public-calibration/r50.json
```

The public records include compressed decision logs, hashes, timing reports and peak images. I kept the full camera streams locally. Recomputing the decisions from the original JPEGs requires those streams or a new recording.

## Play again

Use the [revision 50 environment](../round-entry/monochrome/README.md#reproduce-the-comparison) with the extracted competition kit and the installed practice helpers. Start with a fresh output folder. Timing and file hashes vary between captures.

```bash
cd "$BENCH/maze-return-stairs"
RUN="$OUT/maze-return-stairs"
mkdir -p "$RUN"
RNEW="$RUN/build/release"
BOOKNEW="$RNEW/sdcp-contest.ipynb"
PINNEW=a72691ca5e5820dec42c3766f4498e478ad1cfe8ef79197acdc503c5699e6ddc
"$PY" -I -B qualify.py "$BOOK50" "$SOURCE" "$KIT" "$BENCH" "$OUT/support/installed" \
    "$OUT/support/archive" return.patch "$RUN/build" "$RUN/checks"
cmp build.json "$RNEW/build.json"
cmp "$BOOKNEW" "$RUN/build/copy/sdcp-contest.ipynb"
cmp "$BOOKNEW" "$RUN/checks/normal.ipynb"
"$PY" -I -B test_return.py "$R50" "$KIT" "$PIN50" | cmp - parent-final-unit.json
"$PY" -I -B test_return.py "$RNEW" "$KIT" "$PINNEW" | cmp - trial-final-unit.json

launch=()
if [[ "$OSTYPE" == darwin* ]]
then
    launch=(/usr/bin/caffeinate -i /usr/sbin/taskpolicy -l 0 -t 0)
fi
maze() {
    local name=$1 release=$2 pin=$3 day=$4 seconds=$5
    "${launch[@]}" "$PY" -I -B play.py "$BENCH" "$KIT" "$SOURCE" \
        "$release/sdcp-contest.ipynb" "$RUN/$name" "$pin" --day "$day" --seconds "$seconds" || return 1
    "$PY" -I -B replay.py "$BENCH" "$KIT" "$release" "$RUN/$name" "$pin" \
        --seconds "$seconds" --source "$SOURCE" > "$RUN/$name.json" || return 1
    "$PY" -I -B returns.py "$RUN/$name" > "$RUN/$name-returns.json"
}
maze parent "$R50" "$PIN50" 2026-12-23 600
maze trial "$RNEW" "$PINNEW" 2026-12-23 600
"$PY" -I -B picture.py "$BENCH" "$RUN/parent" "$RUN/trial" "$RUN/comparison.png"
```

A missing turn makes the strict replay exit with an error. For a recording with gaps, this separate command checks the replies that reached the program and labels the result ineligible.

```bash
"$PY" -I -B interrupted.py "$BENCH" "$KIT" "$SOURCE" "$RNEW" "$RUN/trial" "$PINNEW" \
    > "$RUN/interrupted.json"
```

## Check future calibration panels

For four complete single-game practice folders with frame hashing enabled, first build a panel with the [calibrated scorer](../public-calibration/README.md#repeat-the-ten-minute-measurement). The audit checks the installed notebook, all four native gateway reports and every following receipt against the measurements. Set `RELEASE` to the corresponding release directory and `PANEL` to the parent of the four folders.

```bash
games=("$PANEL"/{off_line,blarglike,cavebots,asteroid_capitalist})
records=()
for game in "${games[@]}"
do
    records+=("$game/practice.json")
done
"$PY" -I -B ../public-calibration/score.py measure "${records[@]}" > "$PANEL/full.json"
"$PY" -I -B audit.py "$BENCH" "$RELEASE" "$PANEL/full.json" "${games[@]}"
```
