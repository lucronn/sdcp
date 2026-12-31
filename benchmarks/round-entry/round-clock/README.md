# Three games started and one stopped

“Feel free to spend it on another go.” The writer meant time. My player took the rest of the minute off.

Revision 68 scored 41 on FORFOUR. Revision 69 never pressed Space. It did get three other games moving, scoring 16, 84 and 125 where the previous player scored zero. **I kept revision 68.** [Selection record](outcome.json) · [Six instructions](challenges.json)

## How I checked the wording

On the last opening test, three descriptions used a time reference the player failed to resolve. Revision 69 links a pronoun like “them” to spare seconds nearby. It also recognizes a time balance that is yours to use. The controls still have to say which action starts play and whether the same action permits a retry. [Player changes](opening-timing.patch) · [Prior test](../opening-player/objectives.json)

I replayed the first observation under six layouts. The three instructions went from 0 to 18 correct openings. Both players stayed idle in all 48 conflicting and all 24 incomplete or busy cases. [Checks](test_clock.py) · [Old replies](clock-parent.json) · [New replies](clock.json)

I registered the hashes of two new sets of descriptions, the players and the rules before reading either set. In the first set, an instruction had to work on all six layouts to count. [Registration](https://github.com/lucronn/sdcp/issues/399#issuecomment-8240075788) · [Frozen inputs](freeze.json) · [Instructions](objectives.json)

| New instructions | Revision 68 | Revision 69 |
| --- | ---: | ---: |
| Started when allowed | 13/24 | 15/24 |
| Respected a conflicting start | 24/24 | 24/24 |
| Enabled a retry without permission | 0 | 0 |
| Stayed idle on incomplete or busy observations | 24/24 | 24/24 |

I needed at least 20 starts and a gain of four. Instructions 22 and 32 accounted for the gain. Seven misses affected every layout. Two short questions about losing tripped up just the hold-and-release jump layout with replay enabled. [Earlier player](held-parent.json) · [Challenger](held-candidate.json)

## One minute each

The second set supplied six new goals for familiar games. The organizer alternated the first player, used the same board and control text for both and recorded the peak score visible on consecutive game pictures. Arrows read from revision 68 to 69. Each replay archive contains the requests, pictures and replies. [Seeds and order](registration.json) · [Organizer](study.py) · [Comparison](summary.json)

| Game | Space presses | At 30 s | At 60 s | Replays |
| --- | ---: | ---: | ---: | --- |
| JUMPON | 0 → 83 | 0 → 0 | 0 → 16 | [68](episodes/jumpon/parent.tar.xz) · [69](episodes/jumpon/candidate.tar.xz) |
| ZARTAN | 0 → 80 | 0 → 84 | 0 → 84 | [68](episodes/zartan/parent.tar.xz) · [69](episodes/zartan/candidate.tar.xz) |
| FORFOUR | 27 → 0 | 0 → 0 | 41 → 0 | [68](episodes/forfour/parent.tar.xz) · [69](episodes/forfour/candidate.tar.xz) |
| DESCENTS | 0 → 128 | 0 → 125 | 0 → 125 | [68](episodes/descents/parent.tar.xz) · [69](episodes/descents/candidate.tar.xz) |
| TEETER | 0 → 0 | 0 → 0 | 0 → 0 | [68](episodes/teeter/parent.tar.xz) · [69](episodes/teeter/candidate.tar.xz) |
| FROOOOG | 81 → 81 | 9 → 9 | 9 → 9 | [68](episodes/froooog/parent.tar.xz) · [69](episodes/froooog/candidate.tar.xz) |

At 30 seconds the challenger had two wins and four ties. It took the second half to see the lost game. With the original objective restored, the first response changed at frame four on both FORFOUR and TEETER. The other four games matched throughout. The two changes brought the count to 1,792 of 1,794. [Original wording comparison](canonical.json) · [Selection code](decision.py)

All 3,588 recorded decisions replayed exactly. The recordings contain 3,576 receipts, 14,352 frames, zero invalid attempts and zero input errors.

## Release checks

The script checks all 27 release commands and the matching bytes of two independent builds and the ordinary notebook. The qualification includes 1,112 installed tests, 230 regressions, 13 restart cases, 77 road checks and 144 instruction checks. Revision 69 also passed all 46 board tests from revision 68. Replaying 32 games through one agent gave the same 9,568 decisions as fresh starts, with 31 resets. [Build](build.json) · [Qualification](checks/qualification.json) · [Board tests](grid.json) · [Resets](retained.json)

The four official samples returned 596 decisions with zero timeouts. The slowest took 30.203 ms. The public score estimate stayed at 0.1625 with low confidence, based on only two completed submissions. [Sample checks](sample.json) · [Calibration](estimate.json)

## Reproduce the comparison

Use Bash and the [revision 50 rebuild environment](../monochrome/README.md#reproduce-the-comparison). Keep the pinned Python interpreter (`PY`), benchmark checkout (`BENCH`), competition kit (`KIT`), extracted source (`SOURCE`), licensed practice cache (`CACHE`), output directory (`OUT`) and returned sample archive (`RETURNED`). Keep `R50`, `BOOK50` and `PIN50` from that build. Run the [revision 68 release checks](../known-grid/README.md#reproduce-the-comparison) through the notebook comparisons to set `R68`, `BOOK68` and `PIN68`.

Build revision 69 directly from the revision 50 notebook using the patch in this directory. The commands read the expected notebook hash from [build.json](build.json) and the numeric registration comment ID from [registration.json](registration.json). Run the blocks in one shell with a fresh `$OUT/round-clock` directory.

```bash
set -euo pipefail
cd "$BENCH/round-entry/round-clock"
OUTPUT="$OUT/round-clock"
R69="$OUTPUT/build/release"
BOOK69="$R69/sdcp-contest.ipynb"
PIN69=$("$PY" -I -B -c 'import json, sys; print(json.load(sys.stdin)["notebook"])' < build.json)
COMMENT=$("$PY" -I -B -c 'import json, sys; print(json.load(sys.stdin)["public_comment"])' < registration.json)
export COMMENT
mkdir -p "$OUTPUT"
"$PY" -I -B ../opening-timing/qualify.py "$BOOK50" "$SOURCE" "$KIT" "$BENCH" \
    "$OUT/support/installed" "$OUT/support/archive" "$PWD/opening-timing.patch" "$OUTPUT/build" "$OUTPUT/checks"
cmp build.json "$R69/build.json"
cmp imports.json "$R69/imports.json"
cmp "$BOOK69" "$OUTPUT/build/copy/sdcp-contest.ipynb"
cmp "$BOOK69" "$OUTPUT/checks/normal.ipynb"
```

The paired games use `parent` for revision 68 and `candidate` for revision 69. Replay the earlier published wording and compare with the recorded first observation.

```bash
parent=("$BENCH" "$KIT" "$R68" "$PIN68")
player=("$BENCH" "$KIT" "$R69" "$PIN69")
"$PY" -I -B ../round-clauses/history.py "${player[@]}" > "$OUTPUT/retained.json"
"$PY" -I -B ../round-modifiers/previous.py "${player[@]}" > "$OUTPUT/previous.json"
"$PY" -I -B ../opening-player/recheck.py "${player[@]}" > "$OUTPUT/earlier.json"
"$PY" -I -B ../known-grid/test_grid.py "$R69/modules" "$KIT" > "$OUTPUT/grid.json"
"$PY" -I -B recheck.py "${parent[@]}" > "$OUTPUT/prior-parent.json"
"$PY" -I -B recheck.py "${player[@]}" > "$OUTPUT/prior-candidate.json"
"$PY" -I -B test_clock.py "${parent[@]}" > "$OUTPUT/clock-parent.json"
"$PY" -I -B test_clock.py "${player[@]}" > "$OUTPUT/clock.json"
for report in retained previous earlier grid prior-parent prior-candidate clock-parent clock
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
pair=("$BENCH" "$KIT" "$SOURCE" "$CACHE" "$BOOK68" "$BOOK69" "$PIN69" "$COMMENT")
"$PY" -I -B study.py check "${pair[@]}" . > "$OUTPUT/summary.json"
"$PY" -I -B canonical.py "${player[@]}" . > "$OUTPUT/canonical.json"
cmp canonical.json "$OUTPUT/canonical.json"
"$PY" -I -B ../../public-calibration/score.py estimate sample.json > "$OUTPUT/estimate.json"
cmp estimate.json "$OUTPUT/estimate.json"
"$PY" -I -B decision.py decide "$BENCH" . --comment "$COMMENT" > "$OUTPUT/outcome.json"
cmp outcome.json "$OUTPUT/outcome.json"
```

For a fresh capture, copy [freeze.json](freeze.json) and [challenges.json](challenges.json) into a new directory. Use its path in place of the dot after the `pair` arguments to `study.py`. Run `register`, then `record` and `pack` with `--game NAME --role ROLE` for each player in the order listed in the new `registration.json`. Finish with `summary` and `check`. Reusing `COMMENT` repeats the draw. Timing and capture hashes can vary by host.

To measure the four stock samples again, use the returned reference archive from the revision 50 instructions.

```bash
"$PY" -B "$SOURCE/practice_notebook.py" "$BOOK69" "$OUTPUT/sample" --official "$KIT" \
    --games all --minutes .5 --practice-date 2026-12-23 --practice-seed-salt selected-entry-dec23 \
    --reuse-tool-catalog --hash-frames
"$PY" -B "$BENCH/unfamiliar-game-coverage/verify_stock.py" "$BENCH" "$RETURNED" \
    "$OUTPUT/sample" "$R69" "$OUTPUT/sample.json"
```
