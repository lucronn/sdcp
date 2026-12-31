# The minute was still running

I gave the same player the same opening picture six times. The goal said it could try again “if the minute isn't over.” It skipped the start on all six control layouts. I replaced those four words with “time remains.” It pressed Space on all six.

I made that edit **after scoring**. In the actual test, revision 70 handled 17 of 24 valid openings. Revision 68 handled 16. All six fresh games tied. I kept 68. [Registered rules](https://github.com/lucronn/sdcp/issues/399#issuecomment-8240253022) · [Selection](outcome.json)

## Where the wording mattered

I held the pictures, control text and notebook fixed. For each of the seven missed instructions, I changed one phrase and replayed all six openings. A missed instruction can mean the wrong move or the wrong permission to replay. There were 22 mistakes across the original 42 cases and one after the edits.

| Original phrase | Substitute | Missed layouts before | After |
| --- | --- | ---: | ---: |
| a single attempt | a single run | 6 | 1 |
| Lose early? | If you lose early, | 1 | 0 |
| Lost already? | After a loss, | 1 | 0 |
| Lose a run along the way? | If you lose a run, | 1 | 0 |
| a loss needn't be the end | you can continue after a loss | 6 | 0 |
| the minute isn't over | time remains | 6 | 0 |
| a personal best | your best score | 1 | 0 |

The two phrases with negation changed two decisions at once. The player rejected the opening and stopped interpreting a higher score as better. The four one-layout failures all involved holding to bend and releasing to jump, with retries allowed. The one remaining failure after the edits came on that layout too. [Recorded comparisons](diagnosis.json) · [Reproduction script](diagnose.py) · [Complete descriptions](objectives.json)

## What changed in the player

Revision 70 tracks whether a nearby time reference is singular or plural. It also checks whether a short question about losing introduces the condition for a retry. Only the control legend can tell the player how to start and whether that action can be repeated. [Player changes](opening-timing.patch)

On the [previous panel](../round-clock/objectives.json) the candidate started all 24 valid games and respected all 24 conflicts. It read all 24 score directions correctly, handled 144 extra conflicts and matched the six original opening actions with the timed descriptions. On 48 new instructions it respected all 24 conflicts, kept all 16 of revision 68’s valid openings and gained one. Both players stayed idle in all 24 incomplete or busy cases and made zero unsupported retries. [Extra checks](budget.json) · [Revision 68](held-parent.json) · [Revision 70](held-candidate.json)

## Six fresh games

I registered the hashes of the two players, two independent sets of text and the selection rules before reading the new text. Both players got identical controls and starting boards. I alternated who played first. Each arrow reads from 68 to 70. The replay archives contain the recorded pictures, requests and actions. [Freeze](freeze.json) · [Goals](challenges.json) · [Seeds and order](registration.json) · [Results](summary.json)

| Game | Space presses | At 30 s | At 60 s | Replays |
| --- | ---: | ---: | ---: | --- |
| JUMPON | 68 → 68 | 0 → 0 | 21 → 21 | [68](episodes/jumpon/parent.tar.xz) · [70](episodes/jumpon/candidate.tar.xz) |
| ZARTAN | 0 → 0 | 0 → 0 | 0 → 0 | [68](episodes/zartan/parent.tar.xz) · [70](episodes/zartan/candidate.tar.xz) |
| FORFOUR | 0 → 123 | 0 → 0 | 0 → 0 | [68](episodes/forfour/parent.tar.xz) · [70](episodes/forfour/candidate.tar.xz) |
| DESCENTS | 99 → 99 | 103 → 103 | 103 → 103 | [68](episodes/descents/parent.tar.xz) · [70](episodes/descents/candidate.tar.xz) |
| TEETER | 60 → 60 | 18 → 18 | 29 → 29 | [68](episodes/teeter/parent.tar.xz) · [70](episodes/teeter/candidate.tar.xz) |
| FROOOOG | 0 → 0 | 0 → 0 | 0 → 0 | [68](episodes/froooog/parent.tar.xz) · [70](episodes/froooog/candidate.tar.xz) |

Five games matched on all 299 replies and 1,196 pictures each. In FORFOUR the first move changed. Revision 70 went on to press Space 123 times for zero points. The player needed to turn at least three zeroes into points. On the language test it needed at least 20 valid starts and a gain of four.

All 3,588 recorded decisions replayed with 3,576 receipts, 14,352 pictures, zero errors and zero invalid attempts. Restoring the original descriptions changed frame four in ZARTAN and FROOOOG, leaving 1,792 of 1,794 candidate replies matched. [Original wording check](canonical.json) · [Decision code](decision.py)

I also took the better scoring recording for each of the five games that earned points in the last trial. Revision 70 reproduced all 1,495 replies, including the run worth 41 on FORFOUR. Those were previously recorded inputs. The fresh board still paid zero. [Five earlier paths](paths.json) · [Replay code](paths.py)

## Release checks

The script checks all 27 release commands and the matching bytes of two independent builds and the ordinary notebook. The qualification includes 1,112 installed tests, 230 regressions, 13 restart cases, 77 road checks and 144 instruction checks. Revision 70 also passed all 46 board tests from revision 68. Replaying 32 games through one agent gave the same 9,568 decisions as fresh starts, with 31 resets. [Build](build.json) · [Qualification](checks/qualification.json) · [Board tests](grid.json) · [Resets](retained.json)

Four official samples returned 596 replies with zero timeouts and a maximum latency of 56.415 ms. The two completed Kaggle submissions used for calibration give an estimate of 0.1625 with low confidence. [Official samples](sample.json) · [Estimate](estimate.json)

## Reproduce the comparison

Use Bash and the [revision 50 rebuild environment](../monochrome/README.md#reproduce-the-comparison). Keep the pinned Python interpreter (`PY`), benchmark checkout (`BENCH`), competition kit (`KIT`), extracted source (`SOURCE`), licensed practice cache (`CACHE`), output directory (`OUT`) and returned sample archive (`RETURNED`). Keep `R50`, `BOOK50` and `PIN50` from that build. Run the [revision 68 release checks](../known-grid/README.md#reproduce-the-comparison) through the notebook comparisons to set `R68`, `BOOK68` and `PIN68`.

Build revision 70 directly from the revision 50 notebook using the patch in this directory. The commands read the expected notebook hash from [build.json](build.json) and the numeric registration comment ID from [registration.json](registration.json). Run the blocks in one shell with a fresh `$OUT/time-budget` directory.

```bash
set -euo pipefail
cd "$BENCH/round-entry/time-budget"
OUTPUT="$OUT/time-budget"
R70="$OUTPUT/build/release"
BOOK70="$R70/sdcp-contest.ipynb"
PIN70=$("$PY" -I -B -c 'import json, sys; print(json.load(sys.stdin)["notebook"])' < build.json)
COMMENT=$("$PY" -I -B -c 'import json, sys; print(json.load(sys.stdin)["public_comment"])' < registration.json)
export COMMENT
mkdir -p "$OUTPUT"
"$PY" -I -B ../opening-timing/qualify.py "$BOOK50" "$SOURCE" "$KIT" "$BENCH" \
    "$OUT/support/installed" "$OUT/support/archive" "$PWD/opening-timing.patch" "$OUTPUT/build" "$OUTPUT/checks"
cmp build.json "$R70/build.json"
cmp imports.json "$R70/imports.json"
cmp "$BOOK70" "$OUTPUT/build/copy/sdcp-contest.ipynb"
cmp "$BOOK70" "$OUTPUT/checks/normal.ipynb"
```

The paired games use `parent` for revision 68 and `candidate` for revision 70. Replay the earlier published wording and compare with the recorded first observation.

```bash
parent=("$BENCH" "$KIT" "$R68" "$PIN68")
player=("$BENCH" "$KIT" "$R70" "$PIN70")
"$PY" -I -B ../round-clauses/history.py "${player[@]}" > "$OUTPUT/retained.json"
"$PY" -I -B ../round-modifiers/previous.py "${player[@]}" > "$OUTPUT/previous.json"
"$PY" -I -B ../opening-player/recheck.py "${player[@]}" > "$OUTPUT/old-panel.json"
"$PY" -I -B ../round-clock/recheck.py "${player[@]}" > "$OUTPUT/earlier.json"
"$PY" -I -B test_budget.py "${player[@]}" > "$OUTPUT/budget.json"
"$PY" -I -B ../known-grid/test_grid.py "$R70/modules" "$KIT" > "$OUTPUT/grid.json"
"$PY" -I -B recheck.py "${parent[@]}" > "$OUTPUT/prior-parent.json"
"$PY" -I -B recheck.py "${player[@]}" > "$OUTPUT/prior-candidate.json"
"$PY" -I -B ../round-clock/test_clock.py "${parent[@]}" > "$OUTPUT/clock-parent.json"
"$PY" -I -B ../round-clock/test_clock.py "${player[@]}" > "$OUTPUT/clock.json"
for report in retained previous earlier old-panel budget grid prior-parent prior-candidate clock-parent clock
do
    cmp "$report.json" "$OUTPUT/$report.json"
done

check_briefs() {
    local report="$1"
    shift
    "$PY" -I -B ../scoring-conditions/briefs.py "$@" > "$OUTPUT/$report.json"
    cmp "$report.json" "$OUTPUT/$report.json"
}
check_briefs dev-parent "${parent[@]}"
check_briefs dev-candidate "${player[@]}"
"$PY" -I -B decision.py freeze "$BENCH" . > "$OUTPUT/freeze.json"
cmp freeze.json "$OUTPUT/freeze.json"
check_briefs held-parent "${parent[@]}" --evidence .
check_briefs held-candidate "${player[@]}" --evidence .
```

The dot selects this directory as the source of the published evidence. `objectives.json` supplies the independent opening tests and `challenges.json` supplies the six game descriptions. Regrade the 12 recordings, replay the six candidate runs with their original objectives, then recompute the estimate and selection.

```bash
pair=("$BENCH" "$KIT" "$SOURCE" "$CACHE" "$BOOK68" "$BOOK70" "$PIN70" "$COMMENT")
"$PY" -I -B study.py check "${pair[@]}" . > "$OUTPUT/summary.json"
"$PY" -I -B canonical.py "${player[@]}" . > "$OUTPUT/canonical.json"
cmp canonical.json "$OUTPUT/canonical.json"
"$PY" -I -B ../../public-calibration/score.py estimate sample.json > "$OUTPUT/estimate.json"
cmp estimate.json "$OUTPUT/estimate.json"
"$PY" -I -B decision.py decide "$BENCH" . --comment "$COMMENT" > "$OUTPUT/outcome.json"
cmp outcome.json "$OUTPUT/outcome.json"
"$PY" -I -B diagnose.py "${player[@]}" . > "$OUTPUT/diagnosis.json"
cmp diagnosis.json "$OUTPUT/diagnosis.json"
"$PY" -I -B paths.py "${player[@]}" > "$OUTPUT/paths.json"
cmp paths.json "$OUTPUT/paths.json"
```

For a fresh capture, copy [freeze.json](freeze.json) and [challenges.json](challenges.json) into a new directory. Use its path in place of the dot after the `pair` arguments to `study.py`. Run `register`, then `record` and `pack` with `--game NAME --role ROLE` for each player in the order listed in the new `registration.json`. Finish with `summary` and `check`. Reusing `COMMENT` repeats the draw. Timing and capture hashes can vary by host.

To measure the four stock samples again, use the returned reference archive from the revision 50 instructions.

```bash
"$PY" -B "$SOURCE/practice_notebook.py" "$BOOK70" "$OUTPUT/sample" --official "$KIT" \
    --games all --minutes .5 --practice-date 2026-12-23 --practice-seed-salt selected-entry-dec23 \
    --reuse-tool-catalog --hash-frames
"$PY" -B "$BENCH/unfamiliar-game-coverage/verify_stock.py" "$BENCH" "$RETURNED" \
    "$OUTPUT/sample" "$R70" "$OUTPUT/sample.json"
```
