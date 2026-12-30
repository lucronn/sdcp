# Trying a different patrol after two arcade losses

The old pilot steered down and the new pilot steered up on the same picture at 145.8 seconds. Both had already lost two ships in that part of the course. After turning, the old pilot kept its next ship for 15.6 seconds and the new pilot for 9.2. [Watch the slowed side-by-side comparison](https://lucronn.github.io/sdcp/#replay-d4a173794a6a44f3) · [Check the pictures and command receipts](grades/stock.json)

The registered target required a higher best balance on at least one course and no lower best on the other. Revision 36 missed that target. Both courses use the same public sample game. These practice balances have no conversion to an official leaderboard score in the offline harness. [Four full runs](grades/outcome.json) · [Original registration](https://github.com/lucronn/sdcp/issues/399#issuecomment-8214530070)

| Course | Revision | Best balance | Cash across restarts | Reserve losses | Restarts |
| --- | --- | ---: | ---: | ---: | ---: |
| Stock | 35 | $3,150 | $10,550 | 30 | 4 |
| Stock | 36 | $3,390 | $11,170 | 28 | 3 |
| Fresh | 35 | $2,580 | $10,760 | 33 | 4 |
| Fresh | 36 | $2,410 | $10,100 | 29 | 4 |

Revision 36 took six detours on the stock course and five on the fresh course. Each of the four runs in the table delivered all 2,999 decision pictures and 2,998 following action receipts.

Three other ten-minute attempts missed scheduled observations. The concurrent stock and fresh runs each missed seven. Their best balances were $2,990 and $3,260, with totals of $10,520 and $10,450. A solo stock retry missed two observations and earned $3,300 best and $11,180 total. A separate stock attempt stopped at 486.8 seconds, leaving 2,434 pictures and no closing result. [Three timing failures](grades/failed/) · [Interrupted camera record](grades/interrupted/stock-r36-attempt-2.json)

Kaggle withholds the name, genre and game ID for 28 games. I removed those three fields from the recorded public sample and replayed the first 729 decisions. Revision 36 returned the same full action on every one, including the turn up. This tests the missing fields on familiar pictures. The size and layout of an unseen game's screen can still change what the player reads. [Replay with the identity fields removed](checks/anonymous-brief.json) · [Reproduction code](anonymous_brief.py)

## How the patrol learns

Revision 36 checks the pictured reserve counter on four consecutive decisions. A confirmed loss shows the old count twice and a count one lower twice. The player associates that loss with the observed ship position and accepted steering command 0.4 seconds before the first lower reading. Two such losses with the same direction within eight pixels on the 200-pixel-wide view let it try a different existing waypoint on a later matching visit. A region can trigger once, shield pursuit takes priority, and a new episode clears the memory. [Player patch](patrol.patch) · [Ordinary-entry tests](test_patrol.py)

## Rebuild the two players

Start from the root of a full public SDCP checkout. Use Python 3.12 with venv, Git, a C/C++ compiler, pkg-config, libjpeg development headers, curl and a tar implementation with Zstandard support. Rendering the movie also requires FFmpeg with `libx264`. On a fresh Linux browser host, `python -m playwright install --with-deps chromium` installs Chromium's required system libraries after installing the Python packages. Run the command blocks in one shell. The working directory stays at `benchmarks/round-entry/stock-flight`. [Python dependency pins](../../submission-output/public-roster/owned-reader/arm-linux/requirements.txt) · [Practice environment workflow](../../../.github/workflows/compare-bar-release.yml)

```sh
set -eu
cd benchmarks/round-entry/stock-flight
BENCH=$(cd ../.. && pwd)
OUT=$(mktemp -d)
python3.12 -m venv "$OUT/venv"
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
HELPERS="$BENCH/flight-closing/stock-clock"
```

The loader fetches and verifies the organizer kit and released practice source. The starting revision 33 notebook is in the checkout. The support builder restores four regression archives, builds eight native helpers, and reconstructs the installed source builder. The two patch commands below recover revisions 34 and 35. [Revision 33 notebook](../round-instructions/inputs/r33.ipynb) · [Revision 35 build and qualification](../round-instructions/README.md#rebuild-revisions-34-and-35)

```sh
R33="$BENCH/round-entry/round-instructions/inputs/r33.ipynb"
R34="$OUT/r34"
R35="$OUT/r35"
BOOK35="$R35/sdcp-contest.ipynb"
"$PY" -I -B ../late-road-reply/build.py "$R33" "$SOURCE" "$BENCH" "$OUT/support"
"$PY" -I -B ../tap-response/build.py "$R33" "$SOURCE" "$KIT" "$BENCH" "$R34" \
    --base restart-phrases --patch ../late-road-reply/road.patch
cmp "$R34/build.json" ../late-road-reply/build.json
"$PY" -I -B ../tap-response/build.py "$R34/sdcp-contest.ipynb" "$SOURCE" "$KIT" "$BENCH" "$R35" \
    --base late-road-reply --patch ../round-instructions/round.patch
cmp "$R35/build.json" ../round-instructions/build.json
```

Download the original ten-minute stock game used to develop the patrol rule. Its 97,931,937-byte archive supplies the decision pictures and action ledger. Later steps use the same pictures to restore flight recordings from this experiment. [Archive identity](../../flight-closing/stock-clock/downloads.json) · [Original measurement](../../flight-closing/stock-clock/)

```sh
hash_file() {
    "$PY" -I -B -c 'from hashlib import file_digest; import sys; print(file_digest(open(sys.argv[1], "rb"), "sha256").hexdigest())' "$1"
}
curl -fL https://github.com/lucronn/sdcp/releases/download/stock-flight-balance-pictures/full-stock-flight.tar.zst \
    -o "$OUT/full-stock-flight.tar.zst"
test "$(hash_file "$OUT/full-stock-flight.tar.zst")" = 5b9636e84969f6818a814d53fb57b88ee4a005dd5615a07a4e3eb92cf1412b81
tar -xf "$OUT/full-stock-flight.tar.zst" -C "$OUT" first-stock-flight
ORIGINAL="$OUT/first-stock-flight"
R36="$OUT/r36/release"
BOOK36="$R36/sdcp-contest.ipynb"
"$PY" -I -B qualify.py "$BOOK35" "$SOURCE" "$KIT" "$BENCH" "$OUT/support/installed" \
    "$OUT/support/archive" patrol.patch "$OUT/r36" "$OUT/checks36" "$ORIGINAL"
cmp build.json "$R36/build.json"
cmp imports.json "$R36/imports.json"
cmp "$BOOK36" "$OUT/r36/copy/sdcp-contest.ipynb"
cmp "$BOOK36" "$OUT/checks36/normal.ipynb"
cmp checks/patrol.json "$OUT/checks36/patrol.json"
```

Revision 36 is 757,665 bytes, SHA-256 `1bf6812eb4119185b97a78512dc35133b63f6269293a15d6972f1fe33f0a5d92`. The qualifier compares two patch builds to the ordinary installed builder, restores all 34 Python modules into empty and prepopulated directories, and reruns 1,112 installed tests, 230 regressions, 13 restart cases and 77 road cases. It compares the delayed road-hop replay and every decision in the earlier instruction matrix and held-out deck with their published records. The patrol test replays each of 2,999 original decision JPEGs and checks the recorded steering through the ordinary player. The archive contains one image per decision, so the replay checks pointer actions using that image. The paired live ledgers retain the full pointer programs that each notebook actually sent. [Build and source footprint](checks/qualification.json) · [Patrol cases and recorded losses](checks/patrol.json) · [Player patch](patrol.patch)

## Reproduce the freeze and course draw

The freeze identifies both notebooks and the original qualification receipt, which records machine-specific command timings. Use the distributed qualification receipt to reconstruct its exact bytes. The public comment ID gives the fresh salt `sdcp-patrol-8214530070` and seed `2088941696`. The script checks the notebook bytes and the released recorder and SDK files on every invocation. [Public freeze comment](https://github.com/lucronn/sdcp/issues/399#issuecomment-8214530070) · [Freeze](freeze.json) · [Course registration](registration.json)

```sh
PLAN="$OUT/plan"
FREEZE=fc4e00a7e37dbd1db345d0e95243202d827e5223494141b55bca94d96f53e336
DRAW=af782c95878d4066e9fd33994e067165aa1f3427e85e0e7d7f4204caa7c30549
COMMENT=8214530070
test "$(hash_file freeze.json)" = "$FREEZE"
test "$(hash_file registration.json)" = "$DRAW"
run_study() {
    mode=$1
    shift
    "$PY" -I -B study.py "$mode" "$BENCH" "$SOURCE" "$KIT" "$BOOK35" "$BOOK36" \
        "$PWD/checks/qualification.json" "$PLAN" "$@"
}
run_study freeze
cmp freeze.json "$PLAN/freeze.json"
run_study register "$FREEZE" "$COMMENT"
cmp registration.json "$PLAN/registration.json"
```

## Restore the original games and regrade the pictures

The camera ZIP holds the four full comparison recordings and their organizer rows. It also holds every full-length run that missed decisions and the 2,434 pictures captured before a solo retry stopped at 486.8 seconds. That partial recording retains its original ledger and notebook identity. The restore step verifies each picture and shares identical images across recordings. If you still have the raw capture folders locally, pass `--reuse` with that directory to share verified identical JPEGs on disk. The restore retrieves previously released images from the stock archive unpacked above. [Camera inventory and digest](camera.json) · [Download the flight recordings](https://github.com/lucronn/sdcp/releases/download/stock-flight-patrol-evidence/flight-cameras.zip)

```sh
ZIP="$OUT/flight-cameras.zip"
curl -fL https://github.com/lucronn/sdcp/releases/download/stock-flight-patrol-evidence/flight-cameras.zip -o "$ZIP"
PIN=$("$PY" -I -B -c 'import json; print(json.load(open("camera.json"))["archive_sha256"])')
RUNS="$OUT/restored"
"$PY" -I -B cameras.py restore "$ORIGINAL" "$ZIP" "$RUNS" "$PIN"
GRADES="$OUT/grades"
mkdir "$GRADES"
score() {
    "$PY" -I -B score.py --source "$SOURCE" --helpers "$HELPERS" "$@"
}
score self-test --recording "$RUNS/stock-r35" "$BOOK35" > "$GRADES/checks.json"
for course in stock fresh; do
    score single "$RUNS/$course-r35" "$BOOK35" > "$GRADES/$course-r35.json"
    score single "$RUNS/$course-r36" "$BOOK36" > "$GRADES/$course-r36.json"
    score pair "$RUNS/$course-r35" "$RUNS/$course-r36" "$BOOK35" "$BOOK36" > "$GRADES/$course.json"
    "$PY" -I -B test_patrol.py "$R35" "$R36" "$KIT" "$RUNS/$course-r36" \
        "$GRADES/patrol-$course-r36.json" --replay-only --recorded-arm candidate
    "$PY" -I -B test_patrol.py "$R35" "$R36" "$KIT" "$RUNS/$course-r35" \
        "$GRADES/patrol-$course-r35.json" --replay-only --recorded-arm parent
    for file in "$course" "$course-r35" "$course-r36" "patrol-$course-r35" "patrol-$course-r36"; do
        cmp "grades/$file.json" "$GRADES/$file.json"
    done
done
mkdir -p "$GRADES/failed"
for attempt in "$RUNS"/failed/*; do
    [ -d "$attempt" ] || continue
    name=$(basename "$attempt")
    case "$name" in
        *-r35-attempt-*) book="$BOOK35" ;;
        *-r36-attempt-*) book="$BOOK36" ;;
        *) exit 1 ;;
    esac
    if score single "$attempt" "$book" > "$GRADES/failed/$name.json"; then
        echo "Expected a technical failure in $name" >&2
        exit 1
    fi
    cmp "grades/failed/$name.json" "$GRADES/failed/$name.json"
done
mkdir -p "$GRADES/interrupted"
for attempt in "$RUNS"/interrupted/*; do
    [ -d "$attempt" ] || continue
    name=$(basename "$attempt")
    case "$name" in
        *-r35-attempt-*) book="$BOOK35" ;;
        *-r36-attempt-*) book="$BOOK36" ;;
        *) exit 1 ;;
    esac
    if score interrupted "$attempt" "$book" > "$GRADES/interrupted/$name.json"; then
        echo "Expected an incomplete capture in $name" >&2
        exit 1
    fi
    cmp "grades/interrupted/$name.json" "$GRADES/interrupted/$name.json"
done
"$PY" -I -B summary.py "$PLAN" "$GRADES" --verify grades/outcome.json > "$GRADES/outcome.json"
"$PY" -I -B anonymous_brief.py "$R36" "$KIT" "$RUNS/stock-r35" "$RUNS/stock-r36" \
    "$OUT/anonymous-brief.json"
cmp checks/anonymous-brief.json "$OUT/anonymous-brief.json"
"$PY" -I -B film.py "$BENCH" "$GRADES" "$RUNS" "$OUT/stock-patrol.mp4" > "$OUT/film.json"
```

A complete ten-minute capture has 2,999 decisions on the 20 fps clock and 2,998 following action receipts. The grader verifies the game and notebook identity, every decision JPEG, the closing picture pair, the organizer row and each following receipt. It independently reads the cash counters to compute the largest confirmed balance in one game and the sum across restarts. The paired report locates the first different command and checks the picture, pointer program, sequence durations and both following receipts at that frame. The film reads the first qualifying loss pair from the candidate's patrol replay and identifies the source images used in each scene. [Stock comparison](grades/stock.json) · [Fresh-seed comparison](grades/fresh.json) · [Film record](film.json)

## Run new ten-minute games

The stock pair ran revision 35 first. The fresh pair ran revision 36 first. The initial trial flights ran concurrently and each missed seven scheduled decisions. The qualifying retries ran one browser at a time. A solo retry also missed a handoff. The later runs used a macOS idle-sleep assertion, scheduling tier zero for latency and throughput, and a directory of identical pictures from earlier attempts. The game clock, notebook, recorder and registered seeds stayed fixed. Every attempt remains in the camera archive. The commands below run all four games sequentially in that same within-pair order. A reproduction with four clean first attempts will have an empty failure list. New captures have their own timings, action receipts and camera measurements. The optional picture reference shares matching JPEGs with the original stock recording. The pack command verifies the four new ledgers and records the digest of the resulting archive. [Capture and registration](study.py) · [Recorder](../../flight-closing/stock-clock/capture.py) · [Camera packer](cameras.py)

```sh
NEW="$OUT/new-runs"
mkdir "$NEW"
for arm in stock-r35 stock-r36 fresh-r36 fresh-r35; do
    run_study capture "$FREEZE" "$COMMENT" "$DRAW" "$arm" "$NEW/$arm" \
        --reference-pictures "$ORIGINAL/decision-pictures"
done
"$PY" -I -B cameras.py pack "$ORIGINAL" "$NEW" "$OUT/new-flights.zip" > "$OUT/new-camera.json"
```
