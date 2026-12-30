# The title was gone

In ROLLS both players saw the same title. Four tenths of a second later, the game filled the screen. The field was almost the same gray as the lettering. SDCP kept waiting for the title to go away. [Watch both players in slow motion](../../../media/practice-demos/opening-timing/the-title-was-gone.mp4) · [Frames, edge counts and input receipts](film.json)

I checked the pixels where the letters used to be. Only 154 of 332 marks had changed brightness enough for the old test. Just **14 of 332** still had a strong edge. Revision 52 uses the disappearing edges together with the background change. The dimmed title test keeps it waiting when the lettering is still there. [Control checks](controls.json) · [Patch](opening-timing.patch)

At 0.60 seconds the new player asked for a 400 ms hold. It arrived at 0.80 seconds. By the end of the minute it had delivered 31 extra presses. Both players got one point. The final request had no following observation, so I counted only the presses with receipts. [Revision 50](episodes/rolls/parent.json) · [Revision 52](episodes/rolls/candidate.json)

## When the wording changes

I removed the part of the instructions that says Space will also restart the game. The initial steering should be the same. The old policy could change its third decision just because it had been told how to restart. I made the two readings share steering timing for the first round. An actual retry still needs permission in the instructions.

On twelve earlier recordings, all **3,588** ordinary replies stayed identical. Five games previously agreed for only two replies with the shorter wording. The new pairs agreed for 40 to 201 consecutive replies. Six other openings still diverged early. [Original](parent-prefix.json) · [New](trial-prefix.json) · [Title and retry tests](title-final.json)

## Eight new starts

I froze the notebook bytes and scoring rule before drawing seeds from the public registration comment. Each game ran for one minute per player with identical starting conditions and first-round instructions. The order alternated. A win needed a higher observed score at the end of the minute. These are familiar practice games with new starts. [Registration](https://github.com/lucronn/sdcp/issues/399#issuecomment-8229819931) · [Fixed criteria](freeze.json) · [Draw and controls](registration.json)

| Game | Revision 50 | Revision 52 |
| --- | ---: | ---: |
| PARKING | 10 | 22 |
| NOTTURN | 15 | 36 |
| ROLLS | 1 | 1 |
| SCAFFOLD | 0 | 0 |
| TWHOLS | 2 | 2 |
| ROLFRG | 286 | 365 |
| TEETER | 31 | 19 |
| REFLECTOR | 22 | 1 |

PARKING was 10 to 2 in favor of the old player at halfway. The new one reached **22** at 59.25 seconds. TEETER went the other way, from 31 down to 19. [Scores and source frame numbers](summary.json)

I replayed every one of the **4,784 decisions** against the recorded cameras. The runs included 19,136 pictures and 4,768 follow-up receipts. I then replayed each opening with the retry words restored. [Original wording check](fresh-parent.json) · [New wording check](fresh-candidate.json) · [Selection](outcome.json)

I reproduced the installed revision 52 notebook byte for byte in two builds. The reset check covered 9,568 responses across 32 histories. The four 30-second Kaggle samples matched the returned reference on all 596 pictures and replies. The slowest measured reply in that sample took 38.141 ms. [Build checks](checks/qualification.json) · [Reset checks](history.json) · [Kaggle samples](sample.json)

The new version won **3**, tied **3** and lost **2**. It matched the first five replies on both wordings in **8 of 8** games. The selection required eight matches, three wins, at most one loss, zero positive scores falling to zero and zero input errors. I kept revision 50 for local development.

## Reproduce the comparison

Start in the Bash environment from the [revision 50 rebuild](../monochrome/README.md#reproduce-the-comparison). Keep the verified offline competition kit, the licensed local practice cache and the selected release. Set `RETURNED` to the path of the [returned four-sample archive](https://github.com/lucronn/sdcp/releases/download/bar-redraw/mac-bar-returned.zip). Use a new output directory for each build.

```bash
cd "$BENCH/round-entry/opening-timing"
OUTPUT="$OUT/opening-timing"
R52="$OUTPUT/build/release"
BOOK52="$R52/sdcp-contest.ipynb"
PIN52=3679a4ad0b8e503ec41bc4566f884ffbd8d8438d818d3a5dc7ffd40a2d103529
mkdir -p "$OUTPUT"
"$PY" -I -B qualify.py "$BOOK50" "$SOURCE" "$KIT" "$BENCH" "$OUT/support/installed" \
    "$OUT/support/archive" opening-timing.patch "$OUTPUT/build" "$OUTPUT/checks"
cmp build.json "$R52/build.json"
cmp imports.json "$R52/imports.json"
cmp "$BOOK52" "$OUTPUT/build/copy/sdcp-contest.ipynb"
cmp "$BOOK52" "$OUTPUT/checks/normal.ipynb"
parent=("$BENCH" "$KIT" "$R50" "$PIN50")
trial=("$BENCH" "$KIT" "$R52" "$PIN52")
pair=("$BENCH" "$KIT" "$SOURCE" "$CACHE" "$BOOK50" "$BOOK52" "$PIN52" 8229819931)
old=("$BENCH" "$KIT" "$CACHE" "$R50" "$PIN50")
new=("$BENCH" "$KIT" "$CACHE" "$R52" "$PIN52")
"$PY" -I -B prefix.py "${old[@]}" > "$OUTPUT/parent-prefix.json"
"$PY" -I -B prefix.py "${new[@]}" > "$OUTPUT/trial-prefix.json"
"$PY" -I -B test_controls.py "${trial[@]}" > "$OUTPUT/controls.json"
"$PY" -I -B ../first-round/test_play.py "$BENCH" "$KIT" "$R52" "$OUTPUT/play-final.json" "$PIN52"
"$PY" -I -B ../returning-title/test_title.py "${trial[@]}" > "$OUTPUT/title-final.json"
"$PY" -I -B ../monochrome/test_motion.py "${trial[@]}" > "$OUTPUT/motion.json"
"$PY" -I -B ../landing/test_landing.py "${trial[@]}" > "$OUTPUT/landing.json"
"$PY" -I -B ../round-clauses/blind.py "${trial[@]}" ../round-clauses > "$OUTPUT/words.json"
"$PY" -I -B ../round-clauses/history.py "${parent[@]}" > "$OUTPUT/parent-history.json"
"$PY" -I -B ../round-clauses/history.py "${trial[@]}" > "$OUTPUT/history.json"
for name in parent-prefix trial-prefix controls play-final title-final motion landing words parent-history history
do
    cmp "$name.json" "$OUTPUT/$name.json" || exit 1
done
```

### Regrade the published recordings

These commands verify all sixteen camera archives, score readings and installed replies, then restore the retry clause in a separate replay and verify the selection.

```bash
"$PY" -I -B study.py check "${pair[@]}" .
"$PY" -I -B prefix.py "${old[@]}" --study . > "$OUTPUT/replayed-parent.json"
"$PY" -I -B prefix.py "${new[@]}" --study . > "$OUTPUT/replayed-candidate.json"
cmp fresh-parent.json "$OUTPUT/replayed-parent.json"
cmp fresh-candidate.json "$OUTPUT/replayed-candidate.json"
"$PY" -I -B decision.py check "$BOOK50" "$BOOK52" .
"$PY" -I -B film.py "$BENCH" . "$OUTPUT/rolls.mp4" > "$OUTPUT/film.json"
```

### Run the games again

The original comparison used the macOS launch settings below. The commands record new timings and generate a separate set of evidence hashes. Keep invalid attempts in place when rerunning a failed capture. A completed run is reused.

```bash
launch=()
if [[ "$OSTYPE" == darwin* ]]
then
    launch=(/usr/bin/caffeinate -i /usr/sbin/taskpolicy -l 0 -t 0)
fi
"${launch[@]}" "$PY" -B "$SOURCE/practice_notebook.py" "$BOOK52" "$OUTPUT/sample" --official "$KIT" \
    --games all --minutes .5 --practice-date 2026-12-23 --practice-seed-salt selected-entry-dec23 \
    --reuse-tool-catalog --hash-frames
"$PY" -B "$BENCH/unfamiliar-game-coverage/verify_stock.py" "$BENCH" "$RETURNED" \
    "$OUTPUT/sample" "$R52" "$OUTPUT/sample.json"
"$PY" -I -B decision.py freeze "$BOOK50" "$BOOK52" "$OUTPUT"
"$PY" -I -B study.py register "${pair[@]}" "$OUTPUT"
order=(parent candidate)
for game in parking notturn rolls scaffold twhols rolfrg teeter reflector
do
    for role in "${order[@]}"
    do
        arm=("${pair[@]}" "$OUTPUT" --game "$game" --role "$role")
        "${launch[@]}" "$PY" -I -B study.py record "${arm[@]}" || exit 1
        "$PY" -I -B study.py pack "${arm[@]}" || exit 1
    done
    order=("${order[1]}" "${order[0]}")
done
"$PY" -I -B study.py summary "${pair[@]}" "$OUTPUT"
"$PY" -I -B study.py check "${pair[@]}" "$OUTPUT"
"$PY" -I -B prefix.py "${old[@]}" --study "$OUTPUT" > "$OUTPUT/fresh-parent.json"
"$PY" -I -B prefix.py "${new[@]}" --study "$OUTPUT" > "$OUTPUT/fresh-candidate.json"
"$PY" -I -B decision.py decide "$BOOK50" "$BOOK52" "$OUTPUT"
"$PY" -I -B decision.py check "$BOOK50" "$BOOK52" "$OUTPUT"
```
