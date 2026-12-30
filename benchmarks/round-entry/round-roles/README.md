# One more way to say “play again”

I changed how SDCP connects a short prompt, a single button and the action that starts a second round. Its control is revision 35. Revision 36 tested a different patrol rule that lost points on its second course. Both players in this study use the same movement and timing policy. [Instruction change](round-roles.patch) · [Earlier patrol result](../stock-flight/README.md)

![The same instruction, two recorded openings, and the 3 and 4 lines out of 16 that reproduced both games.](comparison.png)

## What transferred

Two writers supplied their instructions after the notebooks were frozen. I replaced one exact normalized duplicate with a new line from the same writer before running the players. I used the first picture and packet from a real DIVARR recording. Each instruction had to produce the canonical key binding, timing plan and first action on three different play legends. A paraphrase counts once. [Freeze](https://github.com/lucronn/sdcp/issues/399#issuecomment-8216756178) · [Wording and draw](https://github.com/lucronn/sdcp/issues/399#issuecomment-8216770232) · [All 32 lines](deck.json)

| Check | Revision 35 | Revision 37 |
| --- | ---: | ---: |
| Earlier examples used during development | 22/24 | 22/24 |
| Prior independent examples, now used in development | 2/16 | 16/16 |
| Newly written valid instructions understood | 3/16 | 4/16 |
| Newly written adverse instructions enabling timed play | 0/16 | 0/16 |
| Adverse instructions triggering an ordinary opening press | 6/16 | 6/16 |
| Valid instructions matching every move in both familiar recordings | 3/16 | 4/16 |

The language target required at least 12 correct, an improvement over revision 35 and zero timed activations on adverse instructions. Revision 37 missed the first requirement. Both versions still sometimes tried a single opening press on a misleading line. [Control decisions](holdout-parent.json) · [Trial decisions](holdout-candidate.json) · [Results by line](outcome.json)

I replayed all 16 valid instructions on the same one-minute DIVARR and PARKING recordings with their original gameplay legends. Each replay stops at the first different physical move. The fourth match was writer two’s second line. Revision 35 skipped the very first move on both games. Revision 37 pressed Space for 100 ms and matched all **598 recorded decisions**. Archived points belong to the original runs. [Revision 35 replays](replay-parent.json) · [Revision 37 replays](replay-candidate.json) · [Original game pictures](../restart-phrases/transfer/games/) · [Figure sources](figure.json)

## First attempts on two more games

Both players returned `skip` on **every turn**. The longest reply took 17.008 ms. Each game kept showing the same opening picture for the entire minute. My target required at least one win and zero losses at 60 seconds. Both comparisons ended in a tie.

| Practice game | Rev. 35 at 30 s | Rev. 37 at 30 s | Rev. 35 at 60 s | Rev. 37 at 60 s |
| --- | ---: | ---: | ---: | ---: |
| [RPS](episodes/games/rps/capture.json) | 0 | 0 | 0 | 0 |
| [TPUNCH](episodes/games/tpunch/capture.json) | 0 | 0 | 0 | 0 |

Four one-minute runs produced 1,196 replies, 1,192 receipts in subsequent observations and 4,784 frame records. All four completed on their first attempt. The archives store each distinct JPEG once. The referee restored both games and reproduced the score report byte for byte. These are visible scores on two independently written practice games. Kaggle runs the ranked notebook separately. [RPS recording](episodes/games/rps/pictures.tar.xz) · [TPUNCH recording](episodes/games/tpunch/pictures.tar.xz) · [Scores and timing](episodes/summary.json)

## Why the first tap never happened

TPUNCH said “One tap of Space launches your first attempt.” I kept that sentence, the picture, the clock and the gameplay controls. I replaced the second sentence with “If you lose, tap Space again to start over.” Revision 37 went from skipping the first turn to pressing Space for 100 ms. The instruction about a future loss had stopped it from starting.

After the live runs I tried all four sentence combinations on each original first request. I used the two sentences from writer two’s first line as the replacements. Each cell shows what a fresh copy of revision 37 returned on frame four. [First-turn code](opening.py) · [Instructions and replies](opening.json)

| Sentence replaced | RPS | TPUNCH |
| --- | --- | --- |
| Neither | Skip | Skip |
| Start only | One ordinary press | One ordinary press |
| Retry only | Skip | Timed play |
| Both | Timed play | Timed play |

An ordinary press comes from the general opening routine. Timed play means the player requested a 100 ms press and selected a schedule for later turns. I stopped the comparison at the first reply, so the scores above come solely from the registered runs.

## Rebuild and verify

Use a full checkout of the public repository with Python 3.12, a native compiler, pkg-config, libjpeg development headers and Git. Run the setup and build blocks in [the revision 35 instructions](../round-instructions/README.md#rebuild-revisions-34-and-35) through the check of `"$OUT/checks/normal.ipynb"`. They set the shell variables below, fetch the pinned organizer kit, licensed practice games and browser, and rebuild the control. Continue in that same shell.

```sh
cd "$BENCH/round-entry/round-roles"
R37="$OUT/r37/release"
BOOK37="$R37/sdcp-contest.ipynb"
"$PY" -I -B qualify.py "$BOOK35" "$SOURCE" "$KIT" "$BENCH" \
    "$OUT/support/installed" "$OUT/support/archive" round-roles.patch "$OUT/r37" "$OUT/checks37"
cmp build.json "$R37/build.json"
cmp imports.json "$R37/imports.json"
cmp "$BOOK37" "$OUT/r37/copy/sdcp-contest.ipynb"
cmp "$BOOK37" "$OUT/checks37/normal.ipynb"
cmp checks/instructions-candidate.json "$OUT/checks37/instructions-candidate.json"
```

The three builds produced a 756,533-byte notebook with SHA-256 `6f6929b9b267e0605abb3c23d69b7afcc0882cd98e33470c91c2c5c1d5c024f1`. Both clean and stale installs restored all 34 modules. The checks covered 1,112 installed tests, 230 regressions, 13 restarts, a delayed road crossing, 77 road tests, 144 heading and legend combinations, 23 prior safeguards and 45 focused cases. A pilot took a pronoun or an incomplete phrase as a replay gesture in three cases. The final reader rejects those three. [Pilot responses](early-pilot.json) · [Focused checks](checks/instructions-candidate.json) · [Qualification receipt](checks/qualification.json) · [Commands and timings](checks/commands.jsonl)

## Repeat the draw and the language tests

The freeze uses the published qualification receipt because command timings vary by host. It verifies the two installed players and the pinned practice inputs. The public comment supplies the draw ID. The earlier registration excludes the 36 used games, leaving seven tap games and five hold games. Within each group the lowest SHA-256 of `ID:name` selects the game. The integer SHA-256 of `ID:group` modulo eight selects the eligible line from the corresponding writer. [Selection code](panel.py) · [Freeze](freeze.json) · [Draw and exact instructions](registration.json)

```sh
PLAN="$OUT/plan37"
LOCK=e0cff9d40cd4fa0a0f9087fb73e2ebaace272f50d61976ecc542e60c42225b3b
DRAW=a8586f3bae709988eff96ab2d2a5d5c85c1f4f98794548d5236197eef484a079
panel() {
    mode=$1
    shift
    "$PY" -I -B panel.py "$mode" "$BENCH" "$KIT" "$SOURCE" "$CACHE" "$BOOK35" "$BOOK37" "$PLAN" "$@"
}
panel freeze
cmp freeze.json "$PLAN/freeze.json"
panel register "$LOCK" 8216756178 deck.json
cmp registration.json "$PLAN/registration.json"
for role in parent candidate; do
    build="$R35"
    if [ "$role" = candidate ]; then build="$R37"; fi
    pin=$("$PY" -c 'import json,sys; print(json.load(open(sys.argv[1]))["notebook"])' "$build/build.json")
    "$PY" -I -B ../round-instructions/language.py "$BENCH" "$KIT" "$build" deck.json \
        "$OUT/holdout-$role.json" "$pin"
    cmp "holdout-$role.json" "$OUT/holdout-$role.json"
    "$PY" -I -B replay.py "$BENCH" "$KIT" "$CACHE" "$PLAN" deck.json "$build" \
        "$OUT/replay-$role.json" "$role" "$DRAW"
    cmp "replay-$role.json" "$OUT/replay-$role.json"
done
```

## Regrade the two live comparisons

The referee restores the original JPEGs, verifies requests, notebooks and action receipts, and re-reads the on-screen score. Each confirmed record needs two consecutive pictures. Then the outcome checker reconciles the game scores, each language decision and the two familiar trajectories with the registration. [Capture code](play.py) · [Game referee](../one-key/regrade.py) · [Game summary](episodes/summary.json)

```sh
games() {
    mode=$1
    shift
    "$PY" -I -B play.py "$mode" "$BENCH" "$KIT" "$SOURCE" "$CACHE" "$BOOK35" "$BOOK37" "$PLAN" "$DRAW" deck.json "$@"
}
games check episodes
"$PY" -I -B outcome.py . > "$OUT/results37.json"
cmp outcome.json "$OUT/results37.json"
"$PY" -I -B opening.py "$BENCH" "$KIT" "$R37" > "$OUT/opening37.json"
cmp opening.json "$OUT/opening37.json"
"$PY" -I -B figure.py "$BENCH" . "$OUT/comparison.png" > "$OUT/figure.json"
```

To play again, choose a fresh output directory. Each game runs the two notebooks sequentially, with opposite orders between games. After inspecting a technical failure, add `--retry-invalid` to that capture command to preserve the previous attempt and retry it. New runs have their own timing measurements.

```sh
NEW="$OUT/new-episodes37"
games capture "$NEW" rps
games capture "$NEW" tpunch
games summary "$NEW"
games check "$NEW"
```
