# One late hop in Parcel Dash

I held the first `ArrowUp` reply for an extra 250 ms at the practice gateway while Parcel Dash kept running. Both notebooks requested the same 50 ms hop at frame 104. The gateway measured 259 ms from observation to reply, counted it at frame 110 and applied it at frame 112. Revision 33 crossed one row. Revision 34 crossed all eight, lighting the last lamp for a second consecutive picture at frame 190, 9.50 game seconds in. I used one 30-second run per notebook on seed 3387493509 of this author-written practice game. The measurement is the number of rows confirmed by the visible lamps. [46-second comparison](https://lucronn.github.io/sdcp/#replay-61534605797b257b) · [Browser measurements](live.json) · [Registered game and seed](../../road-crossing/rematch/registration.json)

| Event | Revision 33 | Revision 34 |
|---|---:|---:|
| First hop requested / applied | 104 / 112 | 104 / 112 |
| First lamp confirmed | 114 | 114 |
| Reply at frame 116 | Skip | Second hop |
| Total hops in 148 decisions | 1 | 8 |
| Highest row confirmed | 1 | 8 |

At 20 frames per second, the organizer takes a decision every four frames. Revision 33 wanted the receipt at frame 108. Once that frame passed, it kept waiting for the same hop. Revision 34 checks the actual delivery frame, the held key and its one-frame program. It returns `skip` to let the press finish. On the next complete strip it locates the robot, measures the moving traffic on its occupied row and checks the next opening. The players first chose different actions at frame 116. Their JPEGs matched through frame 120, when the second hop took effect. [Player change](road.patch) · [Gateway and lamp checks](live.py) · [Original browser pictures and requests](live-pictures.tar.xz)

## What the recorded pictures tested

I replayed the earlier Parcel Dash recording through each notebook’s ordinary `Agent.step`. Both reproduced all 149 on-time replies, including the same eight key presses. I then changed the delivery timing in memory. The hop requested at frame 104 took effect at 112 in one case and 120 in the other. I supplied the key program at delivery and genuine, retimed JPEGs showing the landing after release. Revision 33 kept request 104 pending. Revision 34 sent the next hop at 116 and 124 respectively. These two delays were constructed for replay. The browser experiment above measured a separate gateway delay. [Original camera archive](../../road-crossing/rematch/cameras/cross.tar.xz) · [Revision 33 replay](parent.json) · [Revision 34 replay](recovered.json)

I checked 23 missing, refused or contradictory receipts. The revised player withheld input on each one, then resumed when fresh pictures put the marker at the curb. Eleven incomplete or conflicting camera and input cases also withheld the next hop until fresh evidence arrived. Three reset cases discarded the previous request. [Focused checks](test_late.py) · [Per-case receipts, picture hashes and replies](recovered.json)

Two patch builds and the ordinary notebook builder produced the same revision 34 SHA-256, `126f1f6c57d599c4e08c39f85e48a8b904266b225f9187fc55cb06ef842f1293`. Only `moving_lanes.py` changed among the 34 installed modules. Early builds broke the existing single-image `locate` call and treated the SDK’s default empty input state as an error on a fresh episode. The final build preserves both. It passed 1,112 installed tests and 230 regression cases. [Build manifest](build.json) · [Pilot results](tests/pilots.json) · [Final qualification](tests/qualification.json)

Revision 34 passed 76 of the 77 historical road checks. `Traffic.test_arrival_and_reset` combined a newly delivered key, an empty held state and an already-landed marker in one observation. On the organizer’s clock the delivery picture still shows the old row and the key is down. The later packet shows the landing and release. I split those events in the test, preserving its road and row sequence. Both notebooks passed all 12 corrected traffic checks. Revision 34 passed all 77 road checks with that fixture. [Fixture change](tests/traffic-clock.patch) · [Revision 33 traffic tests](tests/parent-traffic.json) · [Revision 34 traffic tests](tests/traffic-tests.json) · [Command results](tests/commands.jsonl)

## Rebuild the notebooks and run the focused replay

Run the commands from `benchmarks/round-entry/late-road-reply` in the full public checkout. Set `R33` to the absolute path of the frozen revision 33 notebook and `RUNS` to the original practice runs directory. Set `PY` to the Python executable in the practice environment. I used Python 3.12.11, NumPy 2.5.5, Pillow 13.0.0, Polars 2.2.0, PyArrow 26.0.1, IPython, Git and the C/C++ compilers for the notebook’s native helpers. The preceding revision supplies the source builder and the organizer’s GGA 1.3 SDK and browser dependencies. [Revision 33 build instructions](../restart-phrases/README.md#rebuild-revision-33) · [Practice environment](../one-key/README.md#rebuild-and-replay)

```sh
set -eu
: "${PY:?Set PY to the practice Python executable}"
: "${RUNS:?Set RUNS to the absolute practice runs directory}"
: "${R33:?Set R33 to the absolute revision 33 notebook path}"
BENCH=$(cd ../.. && pwd)
KIT="$RUNS/bar-redraw-20261227/rebuilt/selected/kit"
SOURCE="$RUNS/bar-redraw-20261227/trial/installed"
OUT=$(mktemp -d)
R34="$OUT/r34/sdcp-contest.ipynb"
PARENT=c81683654d1c15579ee4da5d97fe278567c49f8eb1f013a2d2bc00ad79938546
CANDIDATE=126f1f6c57d599c4e08c39f85e48a8b904266b225f9187fc55cb06ef842f1293
CAMERAS="$BENCH/road-crossing/rematch/cameras/cross.tar.xz"

"$PY" -I -B build.py "$R33" "$SOURCE" "$BENCH" "$OUT/support"
for folder in r34 r34-copy; do
    "$PY" -I -B ../tap-response/build.py "$R33" "$SOURCE" "$KIT" "$BENCH" "$OUT/$folder" \
        --base restart-phrases --patch road.patch
done
cmp "$R34" "$OUT/r34-copy/sdcp-contest.ipynb"
cmp build.json "$OUT/r34/build.json"
cmp imports.json "$OUT/r34/imports.json"
"$PY" -I -B test_late.py parent "$R33" "$OUT/support/installed" "$KIT" "$CAMERAS" "$OUT/parent.json"
"$PY" -I -B test_late.py candidate "$R34" "$OUT/r34/modules" "$KIT" "$CAMERAS" "$OUT/recovered.json"
cmp parent.json "$OUT/parent.json"
cmp recovered.json "$OUT/recovered.json"
```

`build.py` verifies revision 33, rebuilds it from the installed source, compiles eight helpers and restores four public camera archives. The wider qualification checks clean installation and replacement of old modules, reruns the historical failure, and records the corrected result separately. Command durations and log hashes can vary by host. [Support builder](build.py) · [Qualification runner](qualify.py) · [Recorded results](tests/qualification.json)

```sh
"$PY" -I -B qualify.py check "$R33" "$OUT/r34" "$OUT/r34-copy" "$BENCH" "$SOURCE" "$KIT" \
    "$OUT/support/installed" "$OUT/support/archive" "$OUT/checks"
```

## Check the browser evidence or repeat the game

In the same shell, grade the published archive directly. The checker restores both runs, verifies the original camera packets and action receipts, and counts a lamp only after it appears in two consecutive pictures. To recreate the film, put FFmpeg 8.1 with libx264 and `ffprobe` on the path. The renderer restores the pictures itself. The published H.264 file has 920 frames at 20 fps and measures 1280 × 720. [Live archive](live-pictures.tar.xz) · [Film measurements](film.json)

```sh
"$PY" -I -B live.py check "$BENCH" "$KIT" . "$CANDIDATE"
"$PY" -I -B film.py "$BENCH" "$KIT" . "$OUT/one-late-hop.mp4" > "$OUT/film.json"
cmp film.json "$OUT/film.json"
```

To play both notebooks again, run the following commands one at a time using the organizer’s Playwright browser. The recorded browser version was 148.0.7778.96. The gateway adds 250 ms once per run. The operating system and browser determine the measured latency and effective frame in a fresh run. `pack` checks the shared opening, the requested inputs and the decision clocks before writing the new measurement. [Live driver](live.py) · [Recorded run](live.json)

```sh
mkdir -p "$OUT/live/runs" "$OUT/live/evidence"
"$PY" -I -B live.py play "$BENCH" "$KIT" "$SOURCE" "$R33" "$OUT/live/runs/parent" "$PARENT"
"$PY" -I -B live.py play "$BENCH" "$KIT" "$SOURCE" "$R34" "$OUT/live/runs/candidate" "$CANDIDATE"
"$PY" -I -B live.py pack "$BENCH" "$KIT" "$OUT/live/runs" "$OUT/live/evidence" "$CANDIDATE"
"$PY" -I -B live.py check "$BENCH" "$KIT" "$OUT/live/evidence" "$CANDIDATE"
```
