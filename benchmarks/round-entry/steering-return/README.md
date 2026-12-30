# Same 299 decisions, different score

On one NOTTURN board, revision 58 scored **0**. On another it got **340**. I compared the two recordings. Of 299 decision screens, 297 differed. Every reply was the same, right down to the duration of all 76 Space presses. [Compare the action sequences](rhythm.json) · [Recompute from the cameras](rhythm.py)

## The restart

The [previous experiment](../round-permission/README.md) found that permission to retry changed the very first turn. I gave single-button games with a hold-to-turn instruction the same opening timing under either wording. A separate check for replay permission, departure, accepted play and a stable return of the opening screen controls the next attempt. [Player patch](opening-timing.patch)

I put both players back on the original board. They tapped for 100 ms, turned for 400 ms and scored six. The title reappeared, then the instructions. The players had made 238 identical decisions. At **47.8 seconds** revision 58 tapped again. The game accepted it. At 48.1 seconds the two screens differed. Revision 50 sat out the rest of the minute. The second round left the best score tied **6–6**. [Watch 20 seconds side by side](../../../media/practice-demos/steering-return/second-turn.mp4) · [Movie measurements](film.json) · [Recovery pair](recovery/summary.json)

I tested the same six-point recording with three versions of the instructions. All three preserved the first 238 replies and requested the same tap. Seven adverse checks covered changed and unstable pictures, a refused receipt, absent permission, conflicting controls, an extra key and a stationary start. The recording test ends at the first new action. [Replay results](replay.json) · [Checks](replay.py)

## Fresh boards

The two games each used four new seeds. Order alternated. Each cell shows the best confirmed score after one minute. The same row always uses the same game and seed.

| Board | PARKING 50 | PARKING 58 | NOTTURN 50 | NOTTURN 58 |
| --- | ---: | ---: | ---: | ---: |
| [1](fresh-1/summary.json) | 18 | **102** | **13** | 0 |
| [2](fresh-2/summary.json) | 21 | **50** | 112 | **340** |
| [3](fresh-3/summary.json) | 30 | **114** | 10 | **96** |
| [4](fresh-4/summary.json) | **134** | 21 | **15** | 0 |

Revision 58 won five pairs and lost three. The two zeroes on NOTTURN failed the requirement to keep a positive score on every board where revision 50 earned points. **I kept revision 50.** The next steering test needs to check whether the player changes its hold when the route changes. A 400 ms turn on a fixed schedule worked very well on one of those boards.

Across 18 one-minute runs I checked 21,528 pictures and 5,364 receipts. All 5,382 actions replayed exactly. Each last action lacks a following observation. The first recovery attempt missed one decision when a reply took 162 ms with 150 ms available. I preserved the [failed clock](recovery/episodes/notturn/candidate.json) and reran the same board. The accepted runs had zero input errors. The reader encountered unreadable digits and recorded zero unconfirmed peaks.

I then replayed all nine candidate recordings with a simple start and an explicit retry. Each version matched all 2,691 actions. That includes the [recovery](recovery/wording.json) and [first](fresh-1/wording.json), [second](fresh-2/wording.json), [third](fresh-3/wording.json) and [fourth](fresh-4/wording.json) sets of new boards. I compared the 0 and 340 recordings after making the selection.

## How I checked it

The first build moved recognized retries into the controller for first-round instructions. That lost timing information in 48 comparison records. I kept explicit retries in their original controller slot and reran the full qualification. All 27 commands passed, including 1,112 installed tests, 230 regressions, 13 restart checks, 77 driving checks and 144 instruction cases. Across 32 archived games the player matched revision 50 on all 9,568 replies and handled 31 resets. [Qualification](checks/qualification.json) · [Archived decisions](retained.json)

The four competition samples ran locally for 30 seconds each, with 596 decisions, 592 receipts and zero timeouts. Two public submissions anchor the local estimate at **0.1625** with low confidence. Both anchors have the same sample results, so the scorer has no measured relationship between gains on these openings and gains on Kaggle. [Sample results](sample.json) · [Estimate](estimate.json) · [Calibration method](../../public-calibration/README.md)

[Registration before play](https://github.com/lucronn/sdcp/issues/399#issuecomment-8234424681) · [Frozen inputs](freeze.json) · [Selection rules](decision.py) · [Decision](outcome.json)

## Reproduce the comparison

Use Bash and the [revision 50 rebuild environment](../monochrome/README.md#reproduce-the-comparison). Keep the installed Python, the competition kit, the licensed practice cache, the extracted source and revision 50. The qualification uses the same patch filename as the earlier steering experiment. Pass the patch from this folder.

```bash
cd "$BENCH/round-entry/steering-return"
OUTPUT="$OUT/steering-return"
R58="$OUTPUT/build/release"
BOOK58="$R58/sdcp-contest.ipynb"
PIN58=1cfd98e53d1e3a76611ef86494edd12f8a7b70b3a826cbf59e2c79ab28585a47
mkdir -p "$OUTPUT"
"$PY" -I -B ../opening-timing/qualify.py "$BOOK50" "$SOURCE" "$KIT" "$BENCH" \
    "$OUT/support/installed" "$OUT/support/archive" "$PWD/opening-timing.patch" "$OUTPUT/build" "$OUTPUT/checks"
cmp build.json "$R58/build.json"
cmp imports.json "$R58/imports.json"
cmp "$BOOK58" "$OUTPUT/build/copy/sdcp-contest.ipynb"
cmp "$BOOK58" "$OUTPUT/checks/normal.ipynb"
player=("$BENCH" "$KIT" "$R58" "$PIN58")
"$PY" -I -B replay.py "${player[@]}" > "$OUTPUT/replay.json"
cmp replay.json "$OUTPUT/replay.json"
"$PY" -I -B ../round-clauses/history.py "${player[@]}" > "$OUTPUT/retained.json"
cmp retained.json "$OUTPUT/retained.json"
```

Regrade the archived cameras, verify all decisions under both wordings, then reproduce the selection and score estimate. The movie uses FFmpeg, Pillow and the published font.

```bash
pair=("$BENCH" "$KIT" "$SOURCE" "$CACHE" "$BOOK50" "$BOOK58" "$PIN58" 8234424681)
"$PY" -I -B decision.py freeze "$BENCH" . > "$OUTPUT/freeze.json"
cmp freeze.json "$OUTPUT/freeze.json"
for cohort in recovery fresh-{1..4}
do
    "$PY" -I -B study.py check "${pair[@]}" . "$cohort"
    "$PY" -I -B replay.py "${player[@]}" --cache "$CACHE" --cohort "$cohort" > "$OUTPUT/$cohort.json"
    cmp "$cohort/wording.json" "$OUTPUT/$cohort.json"
done
"$PY" -I -B decision.py decide "$BENCH" . --comment 8234424681 > "$OUTPUT/outcome.json"
cmp outcome.json "$OUTPUT/outcome.json"
"$PY" -I -B rhythm.py . > "$OUTPUT/rhythm.json"
cmp rhythm.json "$OUTPUT/rhythm.json"
"$PY" -I -B ../../public-calibration/score.py estimate sample.json > "$OUTPUT/estimate.json"
cmp estimate.json "$OUTPUT/estimate.json"
"$PY" -I -B film.py . "$OUTPUT/second-turn.mp4" > "$OUTPUT/film.json"
```

For a fresh capture use a new folder with a copy of [freeze.json](freeze.json). Replace `check` with `register` and the dot after the pair arguments with the new folder. For each game in its registration, run `record` then `pack` with `--game NAME --role ROLE` for each role in the listed order. Run `summary` for that cohort. Timings and capture hashes depend on the host.
