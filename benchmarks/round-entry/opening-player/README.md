# A second try comes after the first

Revision 62 pressed Space when I said I would make the opening move. It managed this on six different control layouts. I changed the order in which SDCP reads instructions. It checks who owns the first move and what input is required before it considers score targets or extra attempts. The controls still decide whether a second press can restart the game. [Player patch](opening-timing.patch) · [Earlier failure](../round-modifiers/held-candidate.json)

## Can it tell whose turn it is?

On the earlier 48 instructions the new build fixed seven missed starts and one start that belonged to me. It made the expected decision on all six layouts for every instruction. I then froze the notebook and the hashes of two independent sets of descriptions. [Prior panel](prior-panel.json) · [Retest](prior-candidate.json) · [Registration](https://github.com/lucronn/sdcp/issues/399#issuecomment-8239107833) · [Frozen inputs and rules](freeze.json)

| Independent opening test | Revision 50 | Revision 66 |
| --- | ---: | ---: |
| Started when allowed | 0/24 | 21/24 |
| Left conflicting starts alone | 24/24 | 24/24 |
| Enabled an unauthorized retry | 0 | 0 |
| Stayed idle on an incomplete or busy observation | 24/24 | 24/24 |

Each instruction had to pass on all six layouts. Those used three gameplay gestures and two different permissions to replay. The three misses all described time left after a loss. In one, “You can use them for another attempt” referred to spare seconds. The player still treated “use” as a possible control instruction. [Instructions 10, 22 and 28](objectives.json) · [Revision 50 replies](held-parent.json) · [Revision 66 replies](held-candidate.json)

## One minute apiece

I used six fresh draws in familiar practice games. The players got the same starting picture, description and controls on each draw. I alternated who went first. The number for each board is the unsigned CRC32 of UTF-8 `opening-player-8239107833:{game}` with the lowercase game name. The counter must be visible on consecutive frames. [Six objectives](challenges.json) · [Seeds and play order](registration.json) · [Counter reader](../one-key/counter.py)

| Game | 50 presses | 66 presses | 50 at 30 s | 66 at 30 s | 50 at 60 s | 66 at 60 s |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| JUMPON | 0 | 76 | 0 | 34 | 0 | 67 |
| ZARTAN | 0 | 120 | 0 | 94 | 0 | 1595 |
| FORFOUR | 0 | 121 | 0 | 0 | 0 | 0 |
| DESCENTS | 0 | 99 | 0 | 70 | 0 | 70 |
| TEETER | 0 | 60 | 0 | 4 | 0 | 28 |
| FROOOOG | 0 | 98 | 0 | 3 | 0 | 4 |

I selected **revision 66**. It scored on five boards where revision 50 scored zero. FORFOUR took 121 presses for zero points. All 3,588 decisions replayed from the archives. The 12 complete recordings contain 3,576 receipts, 14,352 pictures and zero input errors. Restoring the original descriptions produced identical replies for all 1,794 candidate decisions. [Full results](summary.json) · [Original objectives](canonical.json) · [Selection](outcome.json) · [FORFOUR recording](episodes/forfour/candidate.tar.xz)

ZARTAN’s score moved so fast that the confirmation rule missed much of the first 30 seconds. The counter showed 1,299 on frame 593. The highest number seen twice in a row by then was only 94. At 35.9 seconds frames 717 and 718 both showed 1,595. The high score still read 1,595 at the end. [Recorded readings](episodes/zartan/candidate.json) · [Pictures and requests](episodes/zartan/candidate.tar.xz)

Five partial attempts ended with a storage error while saving camera data. DESCENTS stopped after 169 and 227 decisions, FROOOOG after 164 and 237, and TEETER after 229. All recorded receipts through those stops were successful. I kept the failure logs and repeated the affected attempts with the same notebook, seeds and objectives. The 12 complete runs determine the result. [DESCENTS attempts](episodes/descents/candidate.json) · [FROOOOG attempts](episodes/froooog/candidate.json) · [TEETER attempts](episodes/teeter/candidate.json)

## What changed on the old recordings?

On 18 earlier recordings, the same player saw each frame twice, once with the timed description and once with the original objective. All 5,382 pairs of replies agreed, including how long to hold the key. The first 12 recordings reproduced the previous comparison exactly. On the six revision 62 recordings, 1,793 of 1,794 replies also matched the actions actually taken. The exception was the opening move in ZARTAN. Revision 66 pressed Space for 100 ms where revision 62 had skipped. Later pictures still show the old player's game. [Replays](repaired.json) · [Comparison code](retiming.py) · [Earlier recordings](../round-modifiers/summary.json)

The two release builds and the normal rebuild produced identical notebooks. All 27 commands passed, including 1,112 installed checks, 230 regressions, 13 restarts, 77 road tests and the 144-case instruction matrix. All 9,568 decisions in a separate 32-game replay matched across 31 resets. Both score-direction tests passed 24 of 24. [Release checks](checks/qualification.json) · [Reset replay](retained.json) · [Earlier instructions](previous.json)

## What the result means for Kaggle

The four 30-second sample runs returned 596 actions and 592 receipts with zero timeouts. The slowest reply took 23.5 ms. The local estimate stayed at **0.1625**. Confidence is low because the calibration uses two ranked results and the samples cover just four of 16 public games. The six practice scores above are excluded from that calculation. The December 30 ranked entry uses revision 50. [Official sample checks](sample.json) · [Estimate](estimate.json) · [Calibration](../../public-calibration/README.md)

## Reproduce the comparison

Use Bash and the [revision 50 rebuild environment](../monochrome/README.md#reproduce-the-comparison). Keep the pinned Python interpreter (`PY`), benchmark checkout (`BENCH`), competition kit (`KIT`), extracted source (`SOURCE`), licensed practice cache (`CACHE`), output directory (`OUT`) and returned sample archive (`RETURNED`). Keep `R50`, `BOOK50` and `PIN50` from that build. Run the [revision 62 release checks](../round-modifiers/README.md#reproduce-the-comparison) through the notebook comparisons to set `R62` and `PIN62`.

Build revision 66 directly from the revision 50 notebook using the patch in this directory. The commands read the expected notebook hash from [build.json](build.json) and the numeric registration comment ID from [registration.json](registration.json). Run the blocks in one shell with a fresh `$OUT/opening-player` directory.

```bash
set -euo pipefail
cd "$BENCH/round-entry/opening-player"
OUTPUT="$OUT/opening-player"
R66="$OUTPUT/build/release"
BOOK66="$R66/sdcp-contest.ipynb"
PIN66=$("$PY" -I -B -c 'import json, sys; print(json.load(sys.stdin)["notebook"])' < build.json)
COMMENT=$("$PY" -I -B -c 'import json, sys; print(json.load(sys.stdin)["public_comment"])' < registration.json)
export COMMENT
mkdir -p "$OUTPUT"
"$PY" -I -B ../opening-timing/qualify.py "$BOOK50" "$SOURCE" "$KIT" "$BENCH" \
    "$OUT/support/installed" "$OUT/support/archive" "$PWD/opening-timing.patch" "$OUTPUT/build" "$OUTPUT/checks"
cmp build.json "$R66/build.json"
cmp imports.json "$R66/imports.json"
cmp "$BOOK66" "$OUTPUT/build/copy/sdcp-contest.ipynb"
cmp "$BOOK66" "$OUTPUT/checks/normal.ipynb"
```

The paired games use `parent` for revision 50 and `candidate` for revision 66. The previous player is the revision 62 build. The replays compare the original description with the timed objective on each of 18 recordings.

```bash
parent=("$BENCH" "$KIT" "$R50" "$PIN50")
previous=("$BENCH" "$KIT" "$R62" "$PIN62")
player=("$BENCH" "$KIT" "$R66" "$PIN66")
"$PY" -I -B ../round-clauses/history.py "${player[@]}" > "$OUTPUT/retained.json"
"$PY" -I -B ../round-modifiers/previous.py "${player[@]}" > "$OUTPUT/previous.json"
"$PY" -I -B ../scoring-conditions/briefs.py "${previous[@]}" --evidence ../round-modifiers > "$OUTPUT/prior-panel.json"
"$PY" -I -B recheck.py "${player[@]}" > "$OUTPUT/prior-candidate.json"
"$PY" -I -B retiming.py "${player[@]}" > "$OUTPUT/repaired.json"
for report in retained previous prior-panel prior-candidate repaired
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
pair=("$BENCH" "$KIT" "$SOURCE" "$CACHE" "$BOOK50" "$BOOK66" "$PIN66" "$COMMENT")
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
"$PY" -B "$SOURCE/practice_notebook.py" "$BOOK66" "$OUTPUT/sample" --official "$KIT" \
    --games all --minutes .5 --practice-date 2026-12-23 --practice-seed-salt selected-entry-dec23 \
    --reuse-tool-catalog --hash-frames
"$PY" -B "$BENCH/unfamiliar-game-coverage/verify_stock.py" "$BENCH" "$RETURNED" \
    "$OUTPUT/sample" "$R66" "$OUTPUT/sample.json"
```
