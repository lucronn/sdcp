# Reading the instructions for starting and playing again

Five previously idle practice runs regained their full 299-move scoring trajectories on replay. I played two of them again with revision 35 and the alternate wording. DIVARR scored 244 and PARKING scored 30 in 60 seconds. Their earlier runs with that wording scored zero. [All 12 archived pairs](candidate-comparison.json) · [Original pictures and score histories](episodes/summary.json)

![DIVARR at the same instant in two runs](comparison.png)

| Game | Previous at 30 s | Revision 35 at 30 s | Previous at 60 s | Revision 35 at 60 s |
| --- | ---: | ---: | ---: | ---: |
| DIVARR | 0 | 42 | 0 | 244 |
| PARKING | 0 | 4 | 0 | 30 |
| VBOMB | 1 | 0 | 1 | 3 |
| DLASER | 0 | 0 | 0 | 0 |

The comparison for the two familiar games uses the archived revision 33 run. Revision 34 matched its 299 decisions on both. VBOMB and DLASER were drawn after the notebook freeze. They are licensed public practice games outside the competition. Each got one live minute per player with a shared seed and exactly the same controls. Across six measured minutes I checked 1,794 requests, 1,788 following receipts and 7,176 game pictures. The capture log records 0 invalid attempts. The fresh-game target was one win and no losses. Revision 35 had one win, one tie and no losses at 60 seconds. VBOMB first showed a confirmed three at frame 755, or 37.75 seconds. On DLASER both runs had a confirmed zero. The score reader could not read 675 of the candidate’s 1,196 frames, and 562 for the parent. Neither produced a confirmed positive score. [Round registration](registration.json) · [Score evidence](episodes/summary.json)

On the 24 valid lines available during development, the previous player understood two and revision 35 understood 22. On the 16 valid instructions written after the freeze, the result was **0 versus 2**. I required at least 12. Each line had to reproduce the usual action, binding and timing plan on three different gameplay legends. Neither version activated its timed policy on any of the 16 near misses. Both still sent an ordinary opening key on four of them. The only successful new lines were each writer’s first, and those were the two assigned to live games in advance. The live results cover play once the player understood the brief. [Frozen test](https://github.com/lucronn/sdcp/issues/399#issuecomment-8213830692) · [Original independent wording](https://github.com/lucronn/sdcp/issues/399#issuecomment-8213851937) · [Revision 34 decisions](holdout-parent.json) · [Revision 35 decisions](holdout-candidate.json)

The four organizer samples ran for 30 seconds each on both notebooks. All 596 actions and observed camera hashes matched each other and the released reference. All 592 effects with a following observation matched. One reply arrived on a different frame between revisions and took effect at the same decision point. The local harness supplies no official score. Revision 35 remains experimental and the ranked entry was held. [Starter runs](stock.json)

## What changed in the player

Revision 35 reads entering the first round and playing again after a loss as separate instructions. It requires both to bind the same declared key, then checks the gameplay legend and objective before enabling its tap or hold schedule. An ordinary opening press can still work with too little information to choose a schedule. The tests record the opening command, recognized plan and active schedule separately. [Player change](round.patch) · [Opening tests](test_round.py)

I crossed twelve previously recorded opening instructions with twelve gameplay legends on a real opening observation using `Agent.step`. Revision 34 passed 78 of 144 combinations and revision 35 passed all 144. Eleven legends required the same plan, schedule and opening action as the canonical instructions. GPRESS required the player to withhold its timed policy. On an earlier 48-line exercise, the candidate matched the canonical action and plan on all three test legends for 22 of 24 eligible lines, up from 2. Timed activations on the 24 adverse lines fell from one to zero. A pilot accepted five conflicting controls, including an instruction to quit after the gameplay legend. The final player rejected all five. [Parent test cases](checks/instructions-parent.json) · [Candidate test cases](checks/instructions-candidate.json) · [Pilot failures](pilots.json)

## What the twelve recorded games show

I used two one-minute revision 33 recordings per game, one with the usual instructions and one with alternate wording. Revision 34 reproduced all 299 physical commands on each of the 24 recordings. Revision 35 reproduced all twelve usual runs and retained all five scoring runs on the original alternate recordings. On five other games, the original alternate recording showed zero presses. The revised player changed its first move at frame 4. I tested the same alternate text on the usual recording for that game and seed. Revision 35 matched every physical command on all five scoring trajectories. [Revision 34 comparison](parent-comparison.json) · [Revision 35 comparison](candidate-comparison.json) · [Original games, seeds and recordings](../restart-phrases/transfer/)

| Previously silent with the alternate wording | Matched commands on usual tape | Archived score at 30 s | Archived score at 60 s |
|---|---:|---:|---:|
| DIVARR | 299 | 42 | 244 |
| PARKING | 299 | 4 | 30 |
| COLORROLL | 299 | 93 | 429 |
| PINCLIMB | 299 | 101 | 101 |
| NOTTURN | 299 | 3 | 3 |

The scores in the table were earned in the original usual runs. The replay changes only the control heading, validates the organizer request and stops supplying future pictures and receipts to a player at its first different physical action. An omitted Space duration and an explicit 100 ms duration have the same physical effect. SCAFFOLD remained at zero. On GPRESS both archived runs scored zero, even though the ordinary opening press differed between the two wordings. Across the 24 source recordings the referee checked 7,152 following receipts and 28,704 pictures. [Replay implementation](compare.py) · [Score and receipt reader](../one-key/regrade.py)

## Rebuild revisions 34 and 35

Start in the full public repository checkout. Use Python 3.12, Git, a C/C++ compiler and development headers for libjpeg. The practice environment pins Pillow, NumPy, Polars, PyArrow, IPython, Playwright and the organizer protocol dependencies. The browser runs used Chromium 148.0.7778.96. The commands below share one shell and write to a new temporary directory. [Pinned Python packages](../../submission-output/public-roster/owned-reader/arm-linux/requirements.txt) · [Practice environment workflow](../../../.github/workflows/compare-bar-release.yml)

```sh
set -eu
cd benchmarks/round-entry/round-instructions
BENCH=$(cd ../.. && pwd)
OUT=$(mktemp -d)
PY=${PY:-python3.12}
"$PY" -m venv "$OUT/venv"
PY="$OUT/venv/bin/python"
"$PY" -m pip install -r "$BENCH/submission-output/public-roster/owned-reader/arm-linux/requirements.txt"
"$PY" -m playwright install chromium

"$PY" -I -B - "$BENCH" "$OUT" <<'PY'
import json
import sys
from pathlib import Path
from runpy import run_path

bench, out = map(Path, sys.argv[1:])
loader = bench / "submission-output/public-roster/hosted-linux/prepare.py"
release = json.loads((bench / "falling-blocks/bar-redraw/package.json").read_bytes())
run_path(str(loader))["stage"](out / "practice", notebook_release={**release, "release": "bar-redraw"})
PY
SOURCE="$OUT/practice/source"
KIT="$OUT/practice/kit"
CACHE="$OUT/cache"
"$PY" -I -B ../one-key/sources.py "$CACHE"
```

The setup fetches 102 pinned kit files and the released practice source, then rebuilds the original notebook. The separate cache command fetches 172 licensed ABA game programs at commit `cfb39d2f988feb5918eb83697145b5a35adabf58`, crisp-game-lib 1.0.2 and both license notices. It can also verify an existing cache offline. The checkout supplies the camera archives. [Kit pins](../../submission-output/public-roster/hosted-linux/inputs.json) · [Practice source release](https://github.com/lucronn/sdcp/releases/download/bar-redraw/practice-source.tar.gz) · [Source fetcher](../one-key/sources.py) · [Game license](../one-key/LICENSE.txt) · [Runtime license](../one-key/runtime-LICENSE.txt)

The checkout supplies the frozen revision 33 notebook, SHA-256 `c81683654d1c15579ee4da5d97fe278567c49f8eb1f013a2d2bc00ad79938546`. The support builder verifies those bytes, compiles eight native helpers and restores four regression archives. [Revision 33 notebook](inputs/r33.ipynb) · [Historical build from revision 32](../restart-phrases/README.md#rebuild-revision-33) · [Support builder](../late-road-reply/build.py)

```sh
R33="$PWD/inputs/r33.ipynb"
PARENT=126f1f6c57d599c4e08c39f85e48a8b904266b225f9187fc55cb06ef842f1293
CANDIDATE=647872bca94519bf361c98f37bf10a1879757ba7d7d35d6a46a54eb6cbbe0e8f
R34="$OUT/r34"
R35="$OUT/r35/release"
"$PY" -I -B ../late-road-reply/build.py "$R33" "$SOURCE" "$BENCH" "$OUT/support"
"$PY" -I -B ../tap-response/build.py "$R33" "$SOURCE" "$KIT" "$BENCH" "$R34" \
    --base restart-phrases --patch ../late-road-reply/road.patch
cmp ../late-road-reply/build.json "$R34/build.json"
BOOK34="$R34/sdcp-contest.ipynb"
BOOK35="$R35/sdcp-contest.ipynb"
"$PY" -I -B qualify.py "$BOOK34" "$SOURCE" "$KIT" "$BENCH" \
    "$OUT/support/installed" "$OUT/support/archive" round.patch "$OUT/r35" "$OUT/checks"
cmp build.json "$R35/build.json"
cmp imports.json "$R35/imports.json"
cmp "$BOOK35" "$OUT/r35/copy/sdcp-contest.ipynb"
cmp "$BOOK35" "$OUT/checks/normal.ipynb"
```

Both patch builds and the independent installed builder produced the 755,613-byte revision 35 notebook. Only `agent.py` changed. All 34 modules restored in an empty directory and over old files. The run passed 1,112 installed tests, 230 regressions, 13 restart tests and the 77 road tests using the previously corrected traffic fixture. It also reproduced the earlier delayed-hop results. The qualification report identifies each result file. Command durations and log hashes vary across runs. [Qualification](checks/qualification.json) · [Build manifest](build.json) · [Commands and exit codes](checks/commands.jsonl) · [Traffic fixture correction](../late-road-reply/tests/traffic-clock.patch)

## Replay the games and language tests

Run the two notebooks separately against the public JPEG archives. The three comparisons per game are usual wording on the usual recording, alternate wording on the usual recording, and alternate wording on its original recording. The deterministic files below compare byte for byte. Each replay also writes a separate `timing.json` with local callback measurements. [Original recordings](../restart-phrases/transfer/games/) · [Language checker](language.py) · [Held-out instructions](deck.json)

```sh
for role in parent candidate; do
    if [ "$role" = parent ]; then
        BUILD="$R34"
        PIN="$PARENT"
    else
        BUILD="$R35"
        PIN="$CANDIDATE"
    fi
    "$PY" -I -B compare.py "$BENCH" "$KIT" "$CACHE" "$BUILD" "$OUT/replay-$role"
    cmp "$role-comparison.json" "$OUT/replay-$role/comparison.json"
    "$PY" -I -B language.py "$BENCH" "$KIT" "$BUILD" deck.json "$OUT/holdout-$role.json" "$PIN"
    cmp "holdout-$role.json" "$OUT/holdout-$role.json"
    "$PY" -I -B language.py "$BENCH" "$KIT" "$BUILD" ../control-reader/cases.json \
        "$OUT/known-$role.json" "$PIN" --previous
    cmp "known-language-$role.json" "$OUT/known-$role.json"
done
```

## Regrade the published minutes or play them again

Reconstruct the freeze and its four-game registration first. The draw used the public freeze comment number and the first qualifying line from each author for the two unfamiliar games. The checker rederives the pool, seeds, role order and instructions, then compares both manifests with the publication. [Freeze](freeze.json) · [Registration](registration.json) · [Public freeze comment](https://github.com/lucronn/sdcp/issues/399#issuecomment-8213830692)

```sh
LOCK=ab8ddc6ee594578c967c03c068f4f723d47d3b4616a11dc5af52008ba52cd195
DRAW=2b3b4163bbbd3bf2e5785bb2c039cf16dc4d66c6fdd0ce73d85def6b5abcc908
PLAN="$OUT/plan"
"$PY" -I -B panel.py freeze "$BENCH" "$KIT" "$SOURCE" "$CACHE" "$BOOK34" "$BOOK35" "$PLAN"
"$PY" -I -B panel.py register "$BENCH" "$KIT" "$SOURCE" "$CACHE" "$BOOK34" "$BOOK35" "$PLAN" \
    "$LOCK" 8213830692 deck.json
cmp freeze.json "$PLAN/freeze.json"
cmp registration.json "$PLAN/registration.json"
"$PY" -I -B play.py check "$BENCH" "$KIT" "$SOURCE" "$CACHE" "$BOOK34" "$BOOK35" "$PLAN" \
    "$DRAW" deck.json episodes
"$PY" -I -B figure.py "$BENCH" "$PWD" "$OUT/comparison.png" > "$OUT/figure.json"
```

The last command independently restores and measures every registered episode, checks the 299 decisions and 298 following receipts in each minute, and compares the result with the published summary. A score must appear on two consecutive pictures. To collect new live scores, use a fresh output directory and run the games sequentially. DIVARR and PARKING play the candidate. VBOMB and DLASER play both notebooks in the registered order. A host timing failure is retained; the same capture command accepts `--retry-invalid` to resume. New timestamps and callback measurements belong to that run. [Capture and independent scoring](play.py) · [Published live measurements](episodes/summary.json)

```sh
for game in divarr parking vbomb dlaser; do
    "$PY" -I -B play.py capture "$BENCH" "$KIT" "$SOURCE" "$CACHE" "$BOOK34" "$BOOK35" "$PLAN" \
        "$DRAW" deck.json "$OUT/new-episodes" "$game"
done
"$PY" -I -B play.py summary "$BENCH" "$KIT" "$SOURCE" "$CACHE" "$BOOK34" "$BOOK35" "$PLAN" \
    "$DRAW" deck.json "$OUT/new-episodes"
"$PY" -I -B play.py check "$BENCH" "$KIT" "$SOURCE" "$CACHE" "$BOOK34" "$BOOK35" "$PLAN" \
    "$DRAW" deck.json "$OUT/new-episodes"
```

## Check the four organizer starters

The original Mac control run is a publicly released 2,560,125-byte ZIP. Download that exact archive for `starters.py`. The checker pins its SHA-256, `a7c010dccf55d8bf7f31f47a7669212ebeb7373b3391d8ece55b3ffd1a3ca049`. The revision 34 and 35 inputs are complete local practice-run directories, including their installed modules, gateway reports, per-turn ledgers and retained JPEGs. Generate them with the same kit, browser, date and seed salt. The published report records the original measurements. Fresh captures have their own timings, and browser or renderer differences can change the JPEGs. [Reference archive](https://github.com/lucronn/sdcp/releases/download/bar-redraw/mac-bar-returned.zip) · [Reference size and digest](../../falling-blocks/bar-redraw/mac-entry-archive.json) · [Comparison](stock.json)

```sh
curl -fL https://github.com/lucronn/sdcp/releases/download/bar-redraw/mac-bar-returned.zip \
    -o "$OUT/mac-bar-returned.zip"
"$PY" -B "$SOURCE/practice_notebook.py" "$BOOK34" "$OUT/starters-r34" --official "$KIT" \
    --games all --minutes .5 --practice-date 2026-12-23 --practice-seed-salt selected-entry-dec23 \
    --reuse-tool-catalog --hash-frames
"$PY" -B "$SOURCE/practice_notebook.py" "$BOOK35" "$OUT/starters-r35" --official "$KIT" \
    --games all --minutes .5 --practice-date 2026-12-23 --practice-seed-salt selected-entry-dec23 \
    --reuse-tool-catalog --hash-frames
"$PY" -I -B starters.py "$OUT/mac-bar-returned.zip" "$R34" "$OUT/starters-r34" "$OUT/stock.json" \
    --candidate "$R35" "$OUT/starters-r35"
```
