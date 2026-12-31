# Starting and retrying with the same key

Revision 72 scored on four boards where revision 68 stayed at zero. Two wins used fresh wording. On the independent instruction test it understood 15 of 30 valid prompts across all six control layouts. The registered minimum was 25, so revision 68 remains the selected local player. [Selection](outcome.json) · [Rules posted before testing](https://github.com/lucronn/sdcp/issues/399#issuecomment-8241285057)

## Six one-minute pairs

In DIVARR the fresh instruction began “Start the race with a single tap of Space.” Revision 68 skipped all 299 decisions. Revision 72 asked for a 100 ms press on the first request, 0.2 seconds into the game. The camera first confirmed 52 points at 11.3 seconds. The video plays all 1,196 delivered pictures at their original 20 Hz. [Watch DIVARR](../../../media/practice-demos/gesture-roles/divarr.mp4) · [Video frame checks](film.json) · [Score and action measurements](episodes/divarr/candidate.json)

Both notebooks received the same seed, instructions and gameplay legend within each pair. Revision 68 played first on DIVARR, PARKING and RWHEEL. The table shows revision 68 followed by revision 72. Points are the highest value confirmed on consecutive camera pictures by each checkpoint. The last observations reached 29.8 and 59.8 seconds. [Seeds, instructions and player order](registration.json) · [Paired measurements](summary.json)

| Game | Space presses | Points at 30 s | Points at 60 s | Full camera archives |
| --- | ---: | ---: | ---: | --- |
| DIVARR | 0 → 86 | 0 → 52 | 0 → 52 | [R68](episodes/divarr/parent.tar.xz) · [R72](episodes/divarr/candidate.tar.xz) |
| TWHOLS | 0 → 56 | 0 → 4 | 0 → 8 | [R68](episodes/twhols/parent.tar.xz) · [R72](episodes/twhols/candidate.tar.xz) |
| PARKING | 0 → 0 | 0 → 0 | 0 → 0 | [R68](episodes/parking/parent.tar.xz) · [R72](episodes/parking/candidate.tar.xz) |
| ROLLS | 62 → 62 | 0 → 0 | 6 → 6 | [R68](episodes/rolls/parent.tar.xz) · [R72](episodes/rolls/candidate.tar.xz) |
| RWHEEL | 0 → 71 | 0 → 29 | 0 → 29 | [R68](episodes/rwheel/parent.tar.xz) · [R72](episodes/rwheel/candidate.tar.xz) |
| NOTTURN | 0 → 73 | 0 → 0 | 0 → 3 | [R68](episodes/notturn/parent.tar.xz) · [R72](episodes/notturn/candidate.tar.xz) |

The first four games used fresh prompts chosen from revision 68’s responses alone. RWHEEL and NOTTURN repeated earlier prompts on fresh seeds. At 30 seconds there were three wins and three ties. At one minute there were four wins and two ties. The installed notebooks replayed all 3,588 replies from 14,352 pictures. The 3,576 following receipts reported zero input errors. [Assignment rule](study.py) · [Replay and selection checks](decision.py)

Three first attempts stopped before writing their final practice reports, after 288 decisions on ROLLS, 290 on RWHEEL and 288 on NOTTURN. Their failure records retain the partial trace hashes. I reran each of those attempts from the start on its original seed and kept the registered player order. [ROLLS attempt](episodes/rolls/candidate.json) · [RWHEEL attempt](episodes/rwheel/parent.json) · [NOTTURN attempt](episodes/notturn/candidate.json)

## Which instructions transferred

The change resolves the start gesture, the event ending a round and the retry gesture separately. The gameplay legend still determines what pressing the key does during play. In development, “jump right in” had incorrectly enabled jumping for a turn button. The final build reproduced all 2,691 decisions on nine earlier scoring paths and all 30 valid prompts from the preceding study. [Player patch](round-clauses.patch) · [Earlier scoring paths](paths.json) · [Timed objectives](cross-candidate.json) · [Development instructions](development.json)

On the fresh test each instruction had to produce the correct opening action and subsequent control plan on six layouts. Revision 72 kept every correct response from revision 68. Both respected all 18 conflicting instructions and issued zero unintended retries. [Mixed instructions](deck.json) · [Practice instructions](heads.json) · [R68 decisions](held-parent.json) · [R72 decisions](held-candidate.json)

| Fresh instructions | R68 | R72 |
| --- | ---: | ---: |
| Start once | 3 / 6 | 4 / 6 |
| Start and retry | 3 / 24 | 11 / 24 |
| Stay idle | 18 / 18 | 18 / 18 |

PARKING said “Tap Space to get rolling. If you crash out, tap Space again to start a fresh run.” After scoring, I replaced one sentence at a time on the same opening picture. Rewriting either sentence alone still missed all six layouts. Rewriting both got all six right. [PARKING and the nine other wording tests](localize.json)

For ten missed retry prompts with a single period-space break, I replaced the first part with a direct start, the second part with a direct retry, then both parts together. Three recovered with the first edit alone. All ten recovered with both edits. Two prompts put the retry first, so the paired edit also changed the order of the instructions. [Diagnostic script](../press-meaning/localize.py) · [All responses](localize.json)

I also replayed each candidate recording with the direct start and retry instructions. Five games reproduced all 299 decisions. PARKING differed on the first request at frame four. The recorded score for PARKING is zero. The alternative replay ends at that first difference. [Direct-wording replay](canonical.json)

## Notebook and sample checks

All 27 release commands exited zero. They include 1,112 installed tests, 230 regressions, 13 restart checks and 77 road cases. Across 32 earlier games the challenger matched all 9,568 decisions from fresh instances, including 31 resets. The registered candidate notebook has SHA-256 `46485166ab027f674cff9362c3ec18a7b83fcc4c1418593a055eb72005ad3354`. [Build manifest](build.json) · [Release checks](checks/qualification.json) · [Reset histories](retained.json) · [Frozen inputs and thresholds](freeze.json)

The four official 30-second sample runs matched the recorded reference on all 596 actions and pictures, with 592 receipts and zero input timeouts. The selection checker uses the two public results available at registration. The separate December 31 score check records Kaggle’s completed result for revision 50. [Official samples](sample.json) · [Registration-time estimate](estimate.json) · [Ranked submission](../../public-calibration/leaderboard-r50.json)

## Reproduce the comparison

Use the Bash environment for the revision 50 and revision 68 builds. It supplies the pinned Python interpreter, organizer kit, practice source and licensed game cache. Keep `BOOK50`, `R68`, `BOOK68`, `PIN68` and the support directories from those builds. Start with a fresh `$OUT/gesture-roles` directory. [Revision 50 build](../monochrome/README.md#reproduce-the-comparison) · [Revision 68 build](../known-grid/README.md#reproduce-the-comparison)

```bash
set -euo pipefail
cd "$BENCH/round-entry/gesture-roles"
OUTPUT="$OUT/gesture-roles"
mkdir -p "$OUTPUT"
R72="$OUTPUT/build/release"
BOOK72="$R72/sdcp-contest.ipynb"
PIN72=46485166ab027f674cff9362c3ec18a7b83fcc4c1418593a055eb72005ad3354
COMMENT=8241285057
"$PY" -I -B ../round-clauses/qualify.py "$BOOK50" "$SOURCE" "$KIT" "$BENCH" \
    "$OUT/support/installed" "$OUT/support/archive" "$PWD/round-clauses.patch" \
    "$OUTPUT/build" "$OUTPUT/checks"
cmp build.json "$R72/build.json"
cmp imports.json "$R72/imports.json"
cmp "$BOOK72" "$OUTPUT/build/copy/sdcp-contest.ipynb"
cmp "$BOOK72" "$OUTPUT/checks/normal.ipynb"
```

The dot in the following commands selects the published evidence. The game checker restores each archive, rereads the score from the camera and reproduces each reply from the installed notebook.

```bash
parent=("$BENCH" "$KIT" "$R68" "$PIN68")
candidate=("$BENCH" "$KIT" "$R72" "$PIN72")
pair=("$BENCH" "$KIT" "$SOURCE" "$CACHE" "$BOOK68" "$BOOK72" "$PIN72" "$COMMENT")
"$PY" -I -B ../press-meaning/grade.py "${parent[@]}" . | cmp - held-parent.json
"$PY" -I -B ../press-meaning/grade.py "${candidate[@]}" . | cmp - held-candidate.json
"$PY" -I -B study.py check "${pair[@]}" . | cmp - summary.json
"$PY" -I -B canonical.py "${candidate[@]}" . | cmp - canonical.json
"$PY" -I -B decision.py freeze "$BENCH" . | cmp - freeze.json
"$PY" -I -B decision.py decide "$BENCH" . --comment "$COMMENT" | cmp - outcome.json
"$PY" -I -B ../press-meaning/localize.py "${candidate[@]}" . | cmp - localize.json
"$PY" -I -B ../../public-calibration/score.py estimate sample.json | cmp - estimate.json
```

For new live timings, copy `freeze.json`, `deck.json`, `heads.json` and `held-parent.json` into a fresh capture directory. Point `study.py register` at that directory using the same pair arguments. Run `record` and `pack` for each game with `--game` and `--role` in registered order, followed by `summary` and `check`. The same comment number reproduces the seeds.

To recover the native-speed DIVARR video from its camera archive, run the existing frame renderer on the candidate’s picture ledger and original JPEGs.

```bash
mkdir -p "$OUTPUT/divarr"
tar -xJf episodes/divarr/candidate.tar.xz -C "$OUTPUT/divarr"
tar -cf "$OUTPUT/divarr-camera.tar" -C "$OUTPUT/divarr/candidate" pictures.json \
    -C "$OUTPUT/divarr" pictures
"$PY" -I -B "$BENCH/card-pairs/color-borders/game_film.py" \
    "$OUTPUT/divarr-camera.tar" "$OUTPUT/divarr.mp4"
```
