# One more tap

Revision 71 won three of six game pairs and tied three. It scored 40 in RWHEEL after both players spent the first 30 seconds on zero. But it understood only eight of 30 new instructions on every layout. I kept revision 68.

## How the player read the instructions

I changed one decision. If the player had no plan, could it find one short press that covered both the opening and another try after losing? The new reader checks the complete gesture, button, and purpose. It keeps a working opening even if it can make sense of a later retry. In a previous experiment, interpreting the retry shortened a 400 ms press to 100 ms and the run went from six points to zero. [Player patch](opening-timing.patch) · [Earlier timing comparison](../round-permission/timing-parent.json)

I tested the player on 12 recorded openings crossed with 18 timed objectives. Revision 68 launched on 54 of 216. Revision 71 launched on 130, matching the number that a direct instruction supported. It reproduced all 1,196 actions on four earlier scoring paths and all 299 on the six-point run, including the 400 ms press. I used these recordings while building the change. [Baseline](cross-parent.json) · [Candidate](cross-candidate.json)

On the two older wording tests, correct instructions went from 16 and 12 to 26 and 26 out of 30. All 36 negative examples stayed idle. I also checked 90 combinations of invalid instructions, missing observations, unavailable keys and active inputs. [Earlier wording](prior-parent.json) · [Candidate responses](prior-candidate.json)

## New wording

I froze both players before opening two independent sets of instructions. For each instruction I checked three gameplay layouts, both with labels and written out. All six had to match the expected action and the plan for later rounds. Revision 68 got 5 of 30 valid instructions right. Revision 71 got 8. Both skipped all 18 invalid starts and neither retried on a first-round-only instruction. I had set the minimum at 25. [Plan](https://github.com/lucronn/sdcp/issues/399#issuecomment-8240735256) · [Mixed instructions](deck.json) · [Practice instructions](heads.json) · [Revision 68](held-parent.json) · [Revision 71](held-candidate.json)

After grading, I tried changing just one sentence in the nine missed retry instructions with two sentences. Simplifying the start fixed four. Simplifying the retry fixed three others. Two needed both sentences rewritten. I used the same first picture and the same six layouts. [Sentence comparison](localize.json) · [Replay code](localize.py)

## Six paired games

Both players saw the same objective, controls, game seed and one-minute limit in each pair. I used the first three retry prompts where revision 68 skipped every layout, then one it understood. RWHEEL and NOTTURN used older wording. I alternated which build played first. Scores are in each game's own units. [Draw and prompts](registration.json) · [Comparison](summary.json)

| Game | Space presses | At 30 s | At 60 s | Replays |
| --- | ---: | ---: | ---: | --- |
| DIVARR | 0 → 0 | 0 → 0 | 0 → 0 | [68](episodes/divarr/parent.tar.xz) · [71](episodes/divarr/candidate.tar.xz) |
| TWHOLS | 0 → 56 | 0 → 6 | 0 → 12 | [68](episodes/twhols/parent.tar.xz) · [71](episodes/twhols/candidate.tar.xz) |
| PARKING | 0 → 0 | 0 → 0 | 0 → 0 | [68](episodes/parking/parent.tar.xz) · [71](episodes/parking/candidate.tar.xz) |
| ROLLS | 50 → 50 | 4 → 4 | 5 → 5 | [68](episodes/rolls/parent.tar.xz) · [71](episodes/rolls/candidate.tar.xz) |
| RWHEEL | 0 → 75 | 0 → 0 | 0 → 40 | [68](episodes/rwheel/parent.tar.xz) · [71](episodes/rwheel/candidate.tar.xz) |
| NOTTURN | 0 → 127 | 0 → 3 | 0 → 12 | [68](episodes/notturn/parent.tar.xz) · [71](episodes/notturn/candidate.tar.xz) |

TWHOLS was the one win on new wording. In DIVARR and PARKING, neither player pressed Space. Replacing the heading with a direct instruction changed the first action in both games. On the other four, all 1,196 actions matched. The replay stops at the first difference because later pictures would belong to a different sequence of inputs. [Direct wording replay](canonical.json)

All 3,588 actions from the 12 recordings reproduced exactly. I checked 3,576 receipts and 14,352 pictures, with zero input errors or discarded attempts. [Frozen comparison](freeze.json) · [Grading code](decision.py)

## Release checks

My first draft changed the response to two first-round-only instructions and failed the previous release comparison. I narrowed the change to paired instructions. All 27 commands then passed, including 1,112 installed tests, 230 regressions, 13 restart tests and 77 road checks. Two builds from the patch and the standard installer produced the same notebook. All 46 board checks passed. All 9,568 actions across 32 earlier games matched the control, including 31 resets checked against fresh players. [Build](build.json) · [Checks](checks/qualification.json) · [Board](grid.json) · [Reset histories](retained.json)

The four official half-minute samples completed 596 decisions with 592 receipts and zero timeouts. The local estimate was 0.1625, the midpoint of two previous public scores. It has low confidence and the samples give no evidence about the hidden games. [Sample run](sample.json) · [Estimate](estimate.json) · [Selection](outcome.json)

## Reproduce the comparison

Use Bash and the [revision 50 rebuild environment](../monochrome/README.md#reproduce-the-comparison). Keep the pinned Python interpreter (`PY`), benchmark checkout (`BENCH`), competition kit (`KIT`), extracted source (`SOURCE`), licensed practice cache (`CACHE`), output directory (`OUT`) and returned sample archive (`RETURNED`). Keep `R50`, `BOOK50` and `PIN50` from that build. Run the [revision 68 release checks](../known-grid/README.md#reproduce-the-comparison) through the notebook comparisons to set `R68`, `BOOK68` and `PIN68`.

Build revision 71 directly from the revision 50 notebook using the patch in this directory. The commands read the expected notebook hash from [build.json](build.json) and the numeric registration comment ID from [registration.json](registration.json). Run the blocks in one shell with a fresh `$OUT/press-meaning` directory.

```bash
set -euo pipefail
cd "$BENCH/round-entry/press-meaning"
OUTPUT="$OUT/press-meaning"
R71="$OUTPUT/build/release"
BOOK71="$R71/sdcp-contest.ipynb"
PIN71=$("$PY" -I -B -c 'import json, sys; print(json.load(sys.stdin)["notebook"])' < build.json)
COMMENT=$("$PY" -I -B -c 'import json, sys; print(json.load(sys.stdin)["public_comment"])' < registration.json)
export COMMENT
mkdir -p "$OUTPUT"
"$PY" -I -B ../opening-timing/qualify.py "$BOOK50" "$SOURCE" "$KIT" "$BENCH" \
    "$OUT/support/installed" "$OUT/support/archive" "$PWD/opening-timing.patch" "$OUTPUT/build" "$OUTPUT/checks"
cmp build.json "$R71/build.json"
cmp imports.json "$R71/imports.json"
cmp "$BOOK71" "$OUTPUT/build/copy/sdcp-contest.ipynb"
cmp "$BOOK71" "$OUTPUT/checks/normal.ipynb"
```

The paired games use `parent` for revision 68 and `candidate` for revision 71. Replay the earlier published wording and compare with the recorded first observation.

```bash
parent=("$BENCH" "$KIT" "$R68" "$PIN68")
player=("$BENCH" "$KIT" "$R71" "$PIN71")
"$PY" -I -B ../round-clauses/history.py "${player[@]}" > "$OUTPUT/retained.json"
"$PY" -I -B ../known-grid/test_grid.py "$R71/modules" "$KIT" > "$OUTPUT/grid.json"
"$PY" -I -B test_press.py "${parent[@]}" > "$OUTPUT/prior-parent.json"
"$PY" -I -B test_press.py "${player[@]}" > "$OUTPUT/prior-candidate.json"
"$PY" -I -B crossed.py "${parent[@]}" > "$OUTPUT/cross-parent.json"
"$PY" -I -B crossed.py "${player[@]}" > "$OUTPUT/cross-candidate.json"
"$PY" -I -B decision.py freeze "$BENCH" . > "$OUTPUT/freeze.json"
"$PY" -I -B grade.py "${parent[@]}" . > "$OUTPUT/held-parent.json"
"$PY" -I -B grade.py "${player[@]}" . > "$OUTPUT/held-candidate.json"
for report in retained grid prior-parent prior-candidate cross-parent cross-candidate freeze held-parent held-candidate
do
    cmp "$report.json" "$OUTPUT/$report.json"
done
```

The dot selects this directory as the source of the published evidence. The 36 mixed prompts and 12 practice prompts come from `deck.json` and `heads.json`. Regrade the 12 recordings, replay the six candidate runs with direct instructions, then recompute the estimate and selection.

```bash
pair=("$BENCH" "$KIT" "$SOURCE" "$CACHE" "$BOOK68" "$BOOK71" "$PIN71" "$COMMENT")
"$PY" -I -B study.py check "${pair[@]}" . > "$OUTPUT/summary.json"
"$PY" -I -B canonical.py "${player[@]}" . > "$OUTPUT/canonical.json"
cmp canonical.json "$OUTPUT/canonical.json"
"$PY" -I -B ../../public-calibration/score.py estimate sample.json > "$OUTPUT/estimate.json"
cmp estimate.json "$OUTPUT/estimate.json"
"$PY" -I -B decision.py decide "$BENCH" . --comment "$COMMENT" > "$OUTPUT/outcome.json"
cmp outcome.json "$OUTPUT/outcome.json"
"$PY" -I -B localize.py "${player[@]}" . > "$OUTPUT/localize.json"
cmp localize.json "$OUTPUT/localize.json"
```

For a fresh capture, copy [freeze.json](freeze.json) together with [deck.json](deck.json), [heads.json](heads.json) and [held-parent.json](held-parent.json) into a new directory. Use its path in place of the dot after the `pair` arguments to `study.py`. Run `register`, then `record` and `pack` with `--game NAME --role ROLE` for each player in the order listed in the new `registration.json`. Finish with `summary` and `check`. Reusing `COMMENT` repeats the draw. Timing and capture hashes can vary by host.

To measure the four stock samples again, use the returned reference archive from the revision 50 instructions.

```bash
"$PY" -B "$SOURCE/practice_notebook.py" "$BOOK71" "$OUTPUT/sample" --official "$KIT" \
    --games all --minutes .5 --practice-date 2026-12-23 --practice-seed-salt selected-entry-dec23 \
    --reuse-tool-catalog --hash-frames
"$PY" -B "$BENCH/unfamiliar-game-coverage/verify_stock.py" "$BENCH" "$RETURNED" \
    "$OUTPUT/sample" "$R71" "$OUTPUT/sample.json"
```
