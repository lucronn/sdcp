# One tap to start

When revision 37 could read the first sentence in TPUNCH but missed the instructions for trying again, it skipped every turn. I gave the player a smaller decision. If the instructions clearly authorize a single opening tap, it can press that key once and let go. Repeated play still requires a complete plan. [Original failure](../round-roles/README.md#why-the-first-tap-never-happened) · [Player patch](single-opening.patch)

## Two new practice games

[Watch LIFTUP at half speed](https://lucronn.github.io/sdcp/#replay-ba90fc24d4376994) · [MP4](../../../media/practice-demos/single-opening/one-tap.mp4) · [Camera and action summary](episodes/summary.json)

| Game | Revision 37 Space presses | Revision 38 Space presses | Visible points at 30 s, 37 vs 38 | Visible points at 60 s, 37 vs 38 |
| --- | ---: | ---: | --- | --- |
| [BWALLS](episodes/games/bwalls/capture.json) | 3 | 1 | 0–0 | 0–0 |
| [LIFTUP](episodes/games/liftup/capture.json) | 0 | 1 | 0–0 | 0–0 |

Both players started BWALLS. Revision 37 sent extra presses at 1.0 and 59.2 seconds. The pictures first differed on frame 25. In LIFTUP, revision 37 stayed on the title screen for the full minute. Revision 38 asked for a tap at 0.2 seconds. The game confirmed Space was down at 0.4 seconds, and the two pictures first differed at 0.5 seconds. The new player never held Space to move up. By 12 seconds its screen said GAME OVER.

I wanted a win and no losses. Two ties missed that target. The local practice games supplied the on-screen counters. Kaggle runs a separate competition evaluation across 32 games. All four practice runs completed on the first attempt. The archived comparison covers 1,196 decisions, 1,192 subsequent receipts and 4,784 frame records. [BWALLS camera archive](episodes/games/bwalls/pictures.tar.xz) · [LIFTUP camera archive](episodes/games/liftup/pictures.tar.xz)

## Could it tell when to start?

I froze both notebooks before asking two independent writers for instructions. Each wrote eight lines asking for an immediate tap with no retry instructions and eight where the player should leave Space alone. All 32 passed the duplicate check on the first try. [Before the test](https://github.com/lucronn/sdcp/issues/399#issuecomment-8217048975) · [Wording and game draw](https://github.com/lucronn/sdcp/issues/399#issuecomment-8217059416) · [Exact text](deck.json)

| Fresh wording | Revision 37 | Revision 38 |
| --- | ---: | ---: |
| Gave one tap when asked | 2/16 | 10/16 |
| Pressed when it should have waited | 0/16 | 0/16 |
| Issued another press on the same run | 0 | 0 |

I wanted at least **12 of 16** correct openings and zero mistaken presses. The player gained eight and missed six. One it still missed was “Tap Space once and the opening round begins.” [Check the counts](outcome.json)

I used two original TEETER recordings that start with the same request. After the first decision I followed the recording with the corresponding physical input, either a 100 ms Space press or a skip. Each subsequent observation includes what actually happened to the previous command. The replay would stop at the first unsupported action. All 96 histories per player reached the last turn, for 28,704 decisions each. Three gameplay legends per sentence test consistency. The independent sample size is 16 sentences per group. [Original recordings](../one-key/games/teeter/) · [Revision 37 replies](openings-parent.json) · [Revision 38 replies](openings-candidate.json)

## What changed in the player

A labelled one-button game can have an explicit starting instruction even if the restart wording is missing or unclear. On the first 200 ms observation, the player checks all four pictures, the clock, the available press tool, held inputs, existing program, objective and key assignment. With a valid opening it requests a single 100 ms tap. Later replies in this mode are skips, even if the tap was refused. The organizer's next game resets the decision. A complete timing plan still takes priority.

I put revision 38 on the actual first observations where revision 37 sat still in RPS and TPUNCH. It asked for the correct tap on both. Those checks end at the first reply. The 34 focused checks also cover contradictory instructions, damaged frames, busy inputs, a missing tool, refused actions and reuse of the same player across games. [Checks and first replies](probe.json) · [Verifier](opening.py)

## Rebuild both notebooks

Use a full checkout of the public repository and the pinned Python 3.12 practice environment. Follow the setup and build steps in the [revision 37 instructions](../round-roles/README.md#rebuild-and-verify) through the check of `"$OUT/checks37/instructions-candidate.json"`. Keep that shell open. It has the two prior builders, organizer kit, practice game cache, native dependencies, extracted sources and control notebook.

```sh
cd "$BENCH/round-entry/single-opening"
R38="$OUT/r38/release"
BOOK38="$R38/sdcp-contest.ipynb"
"$PY" -I -B qualify.py "$BOOK37" "$SOURCE" "$KIT" "$BENCH" \
    "$OUT/support/installed" "$OUT/support/archive" single-opening.patch "$OUT/r38" "$OUT/checks38"
cmp build.json "$R38/build.json"
cmp imports.json "$R38/imports.json"
cmp "$BOOK38" "$OUT/r38/copy/sdcp-contest.ipynb"
cmp "$BOOK38" "$OUT/checks38/normal.ipynb"
cmp checks/instructions-candidate.json "$OUT/checks38/instructions-candidate.json"
PIN37=6f6929b9b267e0605abb3c23d69b7afcc0882cd98e33470c91c2c5c1d5c024f1
PIN38=80e43622f71bdc70f94c503cbd22a90eea74d5ea7dfdcb139f0bc3aea8d7de42
"$PY" -I -B opening.py probe "$BENCH" "$KIT" "$R38" "$OUT/probe38.json" "$PIN38"
cmp probe.json "$OUT/probe38.json"
```

All three builds produced the same 758,141-byte notebook. Both clean and stale installs restored all 34 modules. It passed 1,112 installed tests, 230 regressions, 13 restart checks, the delayed crossing and 77 road tests. Timing eligibility and the responses of the timed player matched revision 37 across the 144 combinations of earlier headings and legends, three prior wording sets and the focused cases. Ordinary first presses can change. [Builder](build.py) · [Checks](qualify.py) · [Qualification](checks/qualification.json) · [Commands](checks/commands.jsonl)

## Repeat the selection and instruction checks

The freeze pins the published qualification receipt because command durations are host specific. It verifies the supplied notebooks, original sources and games. Excluding 38 previously used games leaves six tap games and four hold games. The lowest SHA-256 of `ID:name` in each group selects the game. The hash of `ID:group` interpreted as a big-endian integer modulo eight selects the eligible line for the corresponding writer. ID is the public freeze comment number. [Selection code](panel.py) · [Freeze](freeze.json) · [Registration](registration.json)

```sh
PLAN="$OUT/plan38"
LOCK=94e6cc0b6fd4991487995e8a25731a721d91c3850a065375906bb818282f9f31
DRAW=552294e8eb6cdfeab01ca109d2fa11a908f5d70acbc392a197f5cf0ffcaa29d0
panel() {
    mode=$1
    shift
    "$PY" -I -B panel.py "$mode" "$BENCH" "$KIT" "$SOURCE" "$CACHE" "$BOOK37" "$BOOK38" "$PLAN" "$@"
}
panel freeze
cmp freeze.json "$PLAN/freeze.json"
panel register "$LOCK" 8217048975 deck.json
cmp registration.json "$PLAN/registration.json"
for role in parent candidate; do
    build="$R37"
    pin="$PIN37"
    if [ "$role" = candidate ]; then
        build="$R38"
        pin="$PIN38"
    fi
    "$PY" -I -B opening.py measure "$BENCH" "$KIT" "$build" "$OUT/openings-$role.json" \
        "$pin" "$PLAN" "$DRAW" deck.json "$role"
    cmp "openings-$role.json" "$OUT/openings-$role.json"
done
```

## Regrade the games

The referee reconstructs the organizer requests from the original JPEGs. It verifies actions, receipts, timing and the on-screen counters. A record requires two consecutive pictures. The comparison uses the best confirmed visible score within each time limit. [Capture and replay](play.py) · [Referee](../one-key/regrade.py) · [Outcome calculation](outcome.py)

```sh
games() {
    mode=$1
    shift
    "$PY" -I -B play.py "$mode" "$BENCH" "$KIT" "$SOURCE" "$CACHE" "$BOOK37" "$BOOK38" "$PLAN" "$DRAW" deck.json "$@"
}
games check episodes
"$PY" -I -B outcome.py . > "$OUT/results38.json"
cmp outcome.json "$OUT/results38.json"
```

To play again, choose a fresh directory. Both players get the same practice seed, legend and instructions within each pair. Their order is reversed for the second game. After inspecting a technical failure, append `--retry-invalid` to its capture command to keep the failed attempt and retry it.

```sh
NEW="$OUT/new-episodes38"
games capture "$NEW" bwalls
games capture "$NEW" liftup
games summary "$NEW"
games check "$NEW"
```

## Render the comparison

The renderer uses the original 640 × 400 JPEGs. It pauses at the first decision and confirmation, plays the opening at half speed, then shows the pictures at 12 and 59.8 seconds. The final chart uses the independent wording comparison. The video receipt lists the source JPEG hashes and the duration of each scene. [Renderer](film.py) · [Video receipt](film.json)

```sh
"$PY" -I -B film.py "$BENCH" "$OUT/one-tap.mp4" > "$OUT/film38.json"
```
