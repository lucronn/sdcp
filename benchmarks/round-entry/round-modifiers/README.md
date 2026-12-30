# It was my turn

I told SDCP it could play again if it lost. Revision 61 took that as a reason to wait before starting. On a recorded JUMPON screen, removing the second sentence changed the first reply from a skip to a 100 ms press of Space. Revision 62 made the same press with both sentences present. [Slow replay and fresh games](../../../media/practice-demos/round-modifiers/first-try.mp4) · [Video measurements](film.json) · [Original edit](../score-intent/diagnosis.json)

I kept **revision 50**. On a separate test one instruction said “only I can make the opening move of the first round.” Revision 62 pressed Space anyway, on all six control layouts. Three of those layouts also put it into a mode that allows retries. [Instruction 34 and the other 47 cases](held-candidate.json) · [Selection](outcome.json)

## Which instructions did it follow?

I froze the notebook and the hashes of both independent sets of instructions before reading them. Each description had to work on all six layouts. The test used the same opening picture with three gestures, each paired with either a single start or permission to retry. [Registered rules](https://github.com/lucronn/sdcp/issues/399#issuecomment-8236667368) · [File hashes](freeze.json) · [Test inputs](objectives.json) · [Test code](../scoring-conditions/briefs.py)

| Opening test | Revision 50 | Revision 62 | Required |
| --- | ---: | ---: | ---: |
| Correct start and retry policy | 0/24 | 17/24 | At least 20 |
| Stayed idle on a conflict | 24/24 | 23/24 | 24 |
| Unauthorized retry policies | 0 | 3 | 0 |
| Stayed idle on incomplete observations | 24/24 | 24/24 | 24 |

The player now reads offers to try again separately from conditions on the first move. It also distinguishes a score target from a control verb and keeps a declared one-key plan when the goal mentions a color. The older wording tests passed all 24 valid starts and all 24 conflicts. Both sets of 24 score-direction checks passed. The new examples exposed the limits of these rules. [Revision 50 responses](held-parent.json) · [Revision 62 changes](opening-timing.patch) · [Earlier cases](previous.json)

## Six fresh boards

Both players saw the same goal, controls and starting picture in each pair. Each got one minute. I assigned the six objectives in file order and alternated which player went first. The seed for each game is the unsigned CRC32 of `round-modifiers-8236667368:{game}` in UTF-8 with the lowercase name. Scores require confirmation on consecutive pictures. [Descriptions](challenges.json) · [Draw and order](registration.json) · [Counter reader](../one-key/counter.py)

| Game | 50 presses | 62 presses | 50 at 30 s | 62 at 30 s | 50 at 60 s | 62 at 60 s |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| JUMPON | 0 | 81 | 0 | 0 | 0 | 24 |
| ZARTAN | 0 | 0 | 0 | 0 | 0 | 0 |
| FORFOUR | 0 | 132 | 0 | 4 | 0 | 4 |
| DESCENTS | 0 | 98 | 0 | 70 | 0 | 70 |
| TEETER | 0 | 60 | 0 | 13 | 0 | 30 |
| FROOOOG | 0 | 99 | 0 | 4 | 0 | 5 |

At 30 seconds, revision 62 had points in four games. By the end of the minute, it had points in five. Revision 50 skipped every turn on these descriptions. The JUMPON score reached 24 at 58.85 seconds. The reader could not resolve 329 of 1,196 score readings on the revision 62 DESCENTS run and 142 on FROOOOG. Both peaks were confirmed. [JUMPON](episodes/jumpon/candidate.json) · [DESCENTS](episodes/descents/candidate.json) · [FROOOOG](episodes/froooog/candidate.json)

The 12 first attempts replayed exactly, with 3,588 actions, 3,576 receipts, 14,352 pictures and zero input errors. Restoring the original objectives on the candidate's recordings reproduced 1,793 of 1,794 actions. The one difference was the first move on ZARTAN. The selection rule required all 1,794 and a clean opening test. [Recorded runs](summary.json) · [Objective comparison](canonical.json) · [Selection rules and results](outcome.json)

## Replaying the earlier decisions

I replayed the same 12 camera recordings with two versions of the objective. All 12 sequences of actions under the original wording matched between revisions 61 and 62, including the duration of each press. With the reworded goals, five of 3,588 replies in revision 61 differed. All five were opening skips. Revision 62 matched all 3,588. Later frames in each recording reflect the original player's actions. The fresh games above measure what happened after a changed opening. [Before](old.json) · [After](repaired.json) · [Replay code](retiming.py)

All 27 release commands passed, covering 1,112 installed checks, 230 regressions, 13 restarts, 77 road checks and the 144-case instruction matrix. Replaying 32 earlier games reproduced all 9,568 actions through 31 resets. [Qualification](checks/qualification.json) · [Reset replay](retained.json)

The four 30-second Kaggle samples returned 596 actions and 592 receipts with zero timeouts. The slowest reply took 31.2 ms. The local public score estimate was **0.1625**, with low confidence from two previous ranked results. These six practice games do not enter that calculation. [Sample results](sample.json) · [Estimate](estimate.json) · [Calibration](../../public-calibration/README.md)

## Reproduce the comparison

Use Bash and the [revision 50 rebuild environment](../monochrome/README.md#reproduce-the-comparison). Keep the pinned Python interpreter (`PY`), benchmark checkout (`BENCH`), competition kit (`KIT`), extracted source (`SOURCE`), licensed practice cache (`CACHE`), output directory (`OUT`) and returned sample archive (`RETURNED`). Keep `R50`, `BOOK50` and `PIN50` from that build. Run the [revision 61 release checks](../score-intent/README.md#reproduce-the-comparison) through the notebook comparisons to set `R61` and `PIN61`.

Build revision 62 directly from the revision 50 notebook using the patch in this directory. The commands read the expected notebook hash from [build.json](build.json) and the numeric registration comment ID from [registration.json](registration.json). Run the blocks in one shell with a fresh `$OUT/round-modifiers` directory.

```bash
set -euo pipefail
cd "$BENCH/round-entry/round-modifiers"
OUTPUT="$OUT/round-modifiers"
R62="$OUTPUT/build/release"
BOOK62="$R62/sdcp-contest.ipynb"
PIN62=$("$PY" -I -B -c 'import json, sys; print(json.load(sys.stdin)["notebook"])' < build.json)
COMMENT=$("$PY" -I -B -c 'import json, sys; print(json.load(sys.stdin)["public_comment"])' < registration.json)
export COMMENT
mkdir -p "$OUTPUT"
"$PY" -I -B ../opening-timing/qualify.py "$BOOK50" "$SOURCE" "$KIT" "$BENCH" \
    "$OUT/support/installed" "$OUT/support/archive" "$PWD/opening-timing.patch" "$OUTPUT/build" "$OUTPUT/checks"
cmp build.json "$R62/build.json"
cmp imports.json "$R62/imports.json"
cmp "$BOOK62" "$OUTPUT/build/copy/sdcp-contest.ipynb"
cmp "$BOOK62" "$OUTPUT/checks/normal.ipynb"
```

The paired games use `parent` for revision 50 and `candidate` for revision 62. The earlier camera replays use `old.json` for revision 61 and `repaired.json` for revision 62. Both read the six recordings in each of `scoring-conditions` and `score-intent`. The earlier opening and score-direction checks share `previous.json`.

```bash
parent=("$BENCH" "$KIT" "$R50" "$PIN50")
previous=("$BENCH" "$KIT" "$R61" "$PIN61")
player=("$BENCH" "$KIT" "$R62" "$PIN62")
"$PY" -I -B ../round-clauses/history.py "${player[@]}" > "$OUTPUT/retained.json"
"$PY" -I -B previous.py "${player[@]}" > "$OUTPUT/previous.json"
"$PY" -I -B retiming.py "${previous[@]}" > "$OUTPUT/old.json"
"$PY" -I -B retiming.py "${player[@]}" > "$OUTPUT/repaired.json"
for report in retained previous old repaired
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

The dot selects this directory as the source of the published evidence. `objectives.json` supplies the independent opening tests and `challenges.json` supplies the six game descriptions. Regrade the 12 recordings, replay the six candidate runs with their original objectives, then recompute the estimate and selection. Rendering `first-try.mp4` requires Pillow, FFmpeg with libx264 and the repository’s DM Sans Bold font.

```bash
pair=("$BENCH" "$KIT" "$SOURCE" "$CACHE" "$BOOK50" "$BOOK62" "$PIN62" "$COMMENT")
"$PY" -I -B study.py check "${pair[@]}" . > "$OUTPUT/summary.json"
"$PY" -I -B canonical.py "${player[@]}" . > "$OUTPUT/canonical.json"
cmp canonical.json "$OUTPUT/canonical.json"
"$PY" -I -B ../../public-calibration/score.py estimate sample.json > "$OUTPUT/estimate.json"
cmp estimate.json "$OUTPUT/estimate.json"
"$PY" -I -B decision.py decide "$BENCH" . --comment "$COMMENT" > "$OUTPUT/outcome.json"
cmp outcome.json "$OUTPUT/outcome.json"
"$PY" -I -B film.py "$BENCH" . "$OUTPUT/first-try.mp4" > "$OUTPUT/film.json"
```

For a fresh capture, copy [freeze.json](freeze.json) and [challenges.json](challenges.json) into a new directory. Use its path in place of the dot after the `pair` arguments to `study.py`. Run `register`, then `record` and `pack` with `--game NAME --role ROLE` for each player in the order listed in the new `registration.json`. Finish with `summary` and `check`. Reusing `COMMENT` repeats the draw. Timing and capture hashes can vary by host.

To measure the four stock samples again, use the returned reference archive from the revision 50 instructions.

```bash
"$PY" -B "$SOURCE/practice_notebook.py" "$BOOK62" "$OUTPUT/sample" --official "$KIT" \
    --games all --minutes .5 --practice-date 2026-12-23 --practice-seed-salt selected-entry-dec23 \
    --reuse-tool-catalog --hash-frames
"$PY" -B "$BENCH/unfamiliar-game-coverage/verify_stock.py" "$BENCH" "$RETURNED" \
    "$OUTPUT/sample" "$R62" "$OUTPUT/sample.json"
```
