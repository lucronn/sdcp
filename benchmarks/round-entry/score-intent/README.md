# Five decisions cost five games

Both players scored 103 on DESCENTS and skipped all 299 turns on each of the other five games. I kept revision 50. [Watch the thrust comparison and a fresh run at half speed](../../../media/practice-demos/score-intent/space-and-thrust.mp4) · [Video measurements](film.json) · [Selection](outcome.json)

I replayed the six new recordings under the original high-score description. **1,789 of 1,794** requests matched. Each difference occurred at frame 4, the very first decision of a different game. All the later pictures and receipts came from the original recordings, so matching later skips doesn't establish that either player could have played those games. [Decision replay](canonical.json) · [Replay code](canonical.py)

After the comparison, I deleted only the optional retry wording from each goal and repeated the first observation. JUMPON, FORFOUR and TEETER changed from a skip to a 100 ms Space press. ZARTAN and FROOOOG still skipped. DESCENTS still started. This separate check measured one action per game. [Exact edits and actions](diagnosis.json) · [Opening test](diagnosis.py)

## Six fresh boards

Each pair started with the same goal, controls and seed. The seed is the unsigned CRC32 of `score-intent-8236368238:{game}` with the lowercase game name. The order of the goals was fixed before the draw. The starting player alternated between boards. [New goals](challenges.json) · [Registration](registration.json)

| Game | R50 presses | R61 presses | R50 at 30 s | R61 at 30 s | R50 at 60 s | R61 at 60 s |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| JUMPON | 0 | 0 | 0 | 0 | 0 | 0 |
| ZARTAN | 0 | 0 | 0 | 0 | 0 | 0 |
| FORFOUR | 0 | 0 | 0 | 0 | 0 | 0 |
| DESCENTS | 99 | 99 | 103 | 103 | 103 | 103 |
| TEETER | 0 | 0 | 0 | 0 | 0 | 0 |
| FROOOOG | 0 | 0 | 0 | 0 | 0 | 0 |

The counters had to agree across two successive pictures. On DESCENTS, 328 of the 1,196 current-score readings per player were unreadable. Both runs confirmed 103 at frame 293. Regrading all 12 one-minute recordings reproduced 3,588 actions from 14,352 pictures with 3,576 input receipts and zero invalid attempts. [Score reader](../one-key/counter.py) · [R50](episodes/descents/parent.json) · [R61](episodes/descents/candidate.json) · [Run summaries](summary.json)

## One picture, two instructions

I took a DESCENTS recording where Space controls the thruster. I replayed the same pictures, input receipts and controls twice, changing only the goal. Both players pressed Space for 100 ms and then skipped. At 0.6 seconds the requests diverged.

| Goal opening | Revision 60 | Revision 61 |
| --- | ---: | ---: |
| Get the highest score you can. | 100 ms | 100 ms |
| How high a score can you reach in a minute? | 1,300 ms | 100 ms |

Revision 60 had switched off its score tracking for the question. Revision 61 checks whether a timed goal calls for a rising score and gives priority to limits, targets and instructions to reduce the score. A later input can replace a hold. These are the durations requested. [Player patch](opening-timing.patch) · [Original recording](../scoring-conditions/episodes/descents/candidate.json)

All 46 previous differences disappeared. Each of the **1,794 decisions** on the six retained recordings now matches the original high-score wording, including the original action parameters. The replay keeps the recorded receipts even after a different request. Live play measures the resulting points separately. [Before](old.json) · [After](repaired.json) · [Replay script](retiming.py)

## What happened on new instructions

I froze the player, both independent sets of prompts and the selection rule before opening the prompts. I gave each player the same recorded opening picture, thrust controls and 48 different objectives. An ordinary start required a valid Space press with score-driven timing off. Skipping earned no credit. [Registration](https://github.com/lucronn/sdcp/issues/399#issuecomment-8236368238) · [File hashes and thresholds](freeze.json) · [Prompts](intent.json)

| Across 48 descriptions | R60 | R61 |
| --- | ---: | ---: |
| Started with score tracking for high scores | 14/24 | 20/24 |
| Started with ordinary timing for other goals | 21/24 | 21/24 |
| Incorrectly maximized another goal | 0 | 0 |

Revision 61 missed four high-score prompts. It skipped two and played two with score tracking off. It also skipped three of the contrasting goals. The older six-layout test retained all 22 valid starts, respected every conflicting instruction and stayed idle on the 24 incomplete openings. [R60](intent-previous.json) · [R61](intent-candidate.json) · [Earlier openings](held-candidate.json) · [Test code](intent.py)

## Checks and estimate

All 27 release commands passed, covering 1,112 installed checks, 230 regressions, 13 restarts, 77 road checks and the full 144-case instruction comparison. Replaying 32 earlier games retained all 9,568 decisions through 31 resets. [Qualification](checks/qualification.json) · [Reset replay](retained.json)

The Kaggle samples returned 596 actions in four 30-second runs, with 592 receipts and zero timeouts. The same four opening measurements left the public estimate at **0.1625**, with low confidence from two public scores. [Sample timing](sample.json) · [Calibration](../../public-calibration/README.md) · [Estimate](estimate.json)

The registered evaluator reused the prompt-count variable for game outcomes. When assembling the final report it looked for a file called `intent-wins.json`. The reporting wrapper verifies the registered source hash and renames that local variable inside the game-count loop. It uses the same measurements, thresholds and selection rules. [Original evaluator](decision.py) · [Reporting correction](report.py)

## Reproduce the comparison

Use Bash and the [revision 50 rebuild environment](../monochrome/README.md#reproduce-the-comparison). Keep the installed Python, the competition kit, the licensed practice cache, the extracted source and revision 50. Follow the [previous rebuild through its release checks](../scoring-conditions/README.md#reproduce-the-comparison) to set `R60` and `PIN60`. Use the patch here against revision 50 to build revision 61.

```bash
set -euo pipefail
cd "$BENCH/round-entry/score-intent"
OUTPUT="$OUT/score-intent"
R61="$OUTPUT/build/release"
BOOK61="$R61/sdcp-contest.ipynb"
PIN61=267ecc459c98c79ab6c310d9400f2a71aae0e5f47e80be0a8ebb31150c7ac9dd
mkdir -p "$OUTPUT"
"$PY" -I -B ../opening-timing/qualify.py "$BOOK50" "$SOURCE" "$KIT" "$BENCH" \
    "$OUT/support/installed" "$OUT/support/archive" "$PWD/opening-timing.patch" "$OUTPUT/build" "$OUTPUT/checks"
cmp build.json "$R61/build.json"
cmp imports.json "$R61/imports.json"
cmp "$BOOK61" "$OUTPUT/build/copy/sdcp-contest.ipynb"
cmp "$BOOK61" "$OUTPUT/checks/normal.ipynb"
player=("$BENCH" "$KIT" "$R61" "$PIN61")
parent=("$BENCH" "$KIT" "$R50" "$PIN50")
"$PY" -I -B ../round-clauses/history.py "${player[@]}" > "$OUTPUT/retained.json"
cmp retained.json "$OUTPUT/retained.json"
previous=("$BENCH" "$KIT" "$R60" "$PIN60")
"$PY" -I -B retiming.py "${previous[@]}" > "$OUTPUT/old.json"
"$PY" -I -B retiming.py "${player[@]}" > "$OUTPUT/repaired.json"
"$PY" -I -B intent.py "${previous[@]}" . > "$OUTPUT/intent-previous.json"
"$PY" -I -B intent.py "${player[@]}" . > "$OUTPUT/intent-candidate.json"
for report in old repaired intent-previous intent-candidate
do
    cmp "$report.json" "$OUTPUT/$report.json"
done
for role in parent candidate
do
    args=("${parent[@]}")
    if [[ "$role" == candidate ]]
    then
        args=("${player[@]}")
    fi
    "$PY" -I -B ../scoring-conditions/briefs.py "${args[@]}" > "$OUTPUT/dev-$role.json"
    cmp "dev-$role.json" "$OUTPUT/dev-$role.json"
    "$PY" -I -B ../scoring-conditions/briefs.py "${args[@]}" --evidence . > "$OUTPUT/held-$role.json"
    cmp "held-$role.json" "$OUTPUT/held-$role.json"
done
```

Regrade all 12 recordings, restore the original objective on the six candidate cameras, then reproduce the selection and the estimate. The movie uses FFmpeg, Pillow and the published fonts.

```bash
pair=("$BENCH" "$KIT" "$SOURCE" "$CACHE" "$BOOK50" "$BOOK61" "$PIN61" 8236368238)
"$PY" -I -B decision.py freeze "$BENCH" . > "$OUTPUT/freeze.json"
cmp freeze.json "$OUTPUT/freeze.json"
"$PY" -I -B study.py check "${pair[@]}" . > "$OUTPUT/summary.json"
"$PY" -I -B canonical.py "${player[@]}" . > "$OUTPUT/canonical.json"
cmp canonical.json "$OUTPUT/canonical.json"
"$PY" -I -B report.py decide "$BENCH" . --comment 8236368238 > "$OUTPUT/outcome.json"
cmp outcome.json "$OUTPUT/outcome.json"
"$PY" -I -B diagnosis.py "${player[@]}" . > "$OUTPUT/diagnosis.json"
cmp diagnosis.json "$OUTPUT/diagnosis.json"
"$PY" -I -B ../../public-calibration/score.py estimate sample.json > "$OUTPUT/estimate.json"
cmp estimate.json "$OUTPUT/estimate.json"
"$PY" -I -B film.py "$BENCH" . "$OUTPUT/space-and-thrust.mp4" > "$OUTPUT/film.json"
```

For a fresh capture, copy [freeze.json](freeze.json) and [challenges.json](challenges.json) into a new folder. Use it in place of the dot after the pair arguments. Run `register`, then `record` and `pack` with `--game NAME --role ROLE` for each arm in the registered order. Finish with `summary` and `check`. Timing and capture hashes depend on the host.

To measure the four samples again, use the same kit and the returned reference run from the rebuild instructions.

```bash
"$PY" -B "$SOURCE/practice_notebook.py" "$BOOK61" "$OUTPUT/sample" --official "$KIT" \
    --games all --minutes .5 --practice-date 2026-12-23 --practice-seed-salt selected-entry-dec23 \
    --reuse-tool-catalog --hash-frames
"$PY" -B "$BENCH/unfamiliar-game-coverage/verify_stock.py" "$BENCH" "$RETURNED" \
    "$OUTPUT/sample" "$R61" "$OUTPUT/sample.json"
```
