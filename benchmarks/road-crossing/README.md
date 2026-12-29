# SDCP learns to cross the road

My last crossing player looked for floating logs. Parcel Dash has a road and some trucks. I watched it spend 30 seconds on the curb.

I taught it to find its character, measure traffic and wait for gaps across several lanes. It crossed Parcel Dash in **9.45 seconds on eight taps**. Then it tied the ranked player on all four new games. I fixed how it reads instructions and tried the same four again. The total rose from **2 to 20 rows out of 32**. The original test missed its target.

[Watch Parcel Dash](https://lucronn.github.io/sdcp/#replay-63c6a02a051018c5) · [See the first four ties](https://lucronn.github.io/sdcp/#replay-92de7ac6b18549a8) · [Watch the rematch](https://lucronn.github.io/sdcp/#replay-85f2ee00bd2eb8e3) · [Issue #397](https://github.com/lucronn/sdcp/issues/397)

## One known game, four new games

I compared the notebook I submitted to Kaggle, [#389](https://github.com/lucronn/sdcp/issues/389), with a player built from [#396](../wall-rules/). Both earlier notebooks skipped all 149 recorded Parcel Dash turns. [#389 replay](parent-baseline.json) · [#396 replay](previous-baseline.json) My first attempt at a traffic reader needed 14 taps. I adjusted for the delay between asking for a keypress and seeing it on screen. The [frozen version](https://github.com/lucronn/sdcp/issues/397) waited until 5.2 seconds to ask for its first tap. The first light came on at 5.45 seconds.

After the freeze, three independent coding agents wrote four games. I specified the crossing directions, controls, two settings, scoring and a safe first move for a one-key check. Each author chose the traffic, art and wording. One author wrote the last two. I [registered the games](https://github.com/lucronn/sdcp/issues/397#issuecomment-8178169442) after each opening check earned one light.

| Furthest safe row out of eight | Ranked #389 | Frozen reader | Revised reader on familiar games |
| --- | ---: | ---: | ---: |
| Parcel Dash, known | 0 | 8 | — |
| Pinebell Pass | 0 | 0 | 6 |
| Quay Shift | 2 | 2 | 2 |
| Cabana Crab | 0 | 0 | 8 |
| Lunar Commute | 0 | 0 | 4 |

I needed six rows on Parcel Dash, a higher score on at least two new games, zero losses and all retention checks. I got **zero wins on the four new games**. Both players sent the same 32 movement sequences in Quay Shift and waited the entire time on the other three. The camera pictures matched across all 596 samples per game. [First result](https://github.com/lucronn/sdcp/issues/397#issuecomment-8178234130) · [Full verdict](summary.json) · [Game files](games/) · [Author hashes](authors.json)

## Why the player stood still

Three descriptions explained what a crash did without using a word like “traffic” or “truck.” Quay Shift mentioned trucks, but SDCP read the keys for moving along a lane as extra destinations. It rejected all four routes before the new planner ran.

I shortened the instructions on the recorded pictures. Three waits turned into steps. On Quay Shift, the player waited instead of sending a generic right move. I stopped each replay at the first different action because later pictures depend on which key the player actually pressed. [Diagnostic](openings.json) · [Replay script](openings.py)

I changed how it reads pairs of keys and directions, relative destinations and color descriptions. It now accepts an implied crossing when reaching a new row earns progress and a collision sends the player back. It still needs a visible character and moving lanes before it can act. [Original player patch](traffic.patch) · [Instruction repair](route.patch) · [Rematch plan](https://github.com/lucronn/sdcp/issues/397#issuecomment-8178265093)

On the repeat I used the original wording, the same seeds and the recorded #389 runs. The new reader scored higher three times and tied once. It finished Cabana Crab with eight taps in 10 seconds. In Quay Shift it got the same two rows with four taps. The three incomplete crossings still need work. These are familiar games now. [Rematch scores](followup/results.json) · [Replayed decisions](followup/trial-replay.json)

## How I checked the results

The organizer’s local practice runtime gave each player 30 game seconds, 640 × 400 JPEGs at 20 frames per second and 200 ms per reply. Four pictures arrive together. The [player](traffic.patch) measures how far vehicle edges moved and checks when its character could be clear of traffic in up to five lanes. It requests one key tap at a time, waits for release and checks the receipt and pictured position before continuing. The grader counts visible lights. A repeated row earns no extra point.

I checked 1,490 decisions in the first five pairs, 5,960 pictures and 1,480 subsequent receipts. The slowest reply took 12.89 ms. I verified 596 more decisions, 2,384 pictures and 592 receipts from the revised player. Its slowest reply took 19.00 ms. Each run has 149 decisions and 148 following receipts. The last decision has no following request. All decisions replayed exactly.

| Run | Settings | Opening check | Scores | Decisions | Movie |
| --- | --- | --- | --- | --- | --- |
| Parcel Dash | [Registration](rematch/registration.json) | [One key](rematch/controls.json) | [Rows](rematch/results.json) | [#389](rematch/parent-replay.json) · [Challenger](rematch/trial-replay.json) | [Receipt](rematch/film.json) |
| First attempts | [Registration](transfer/registration.json) | [One key](transfer/controls.json) | [Rows](transfer/results.json) | [#389](transfer/parent-replay.json) · [Challenger](transfer/trial-replay.json) | [Receipt](transfer/film.json) |
| Familiar rematch | [Registration](followup/registration.json) | [One key](followup/controls.json) | [Rows](followup/results.json) | [#389](followup/parent-replay.json) · [Challenger](followup/trial-replay.json) | [Receipt](followup/film.json) |

Both players built here passed 1,112 installed tests, 230 regression checks and 12 traffic tests each. I checked the repair against 10 more tests covering the original instructions, alternative wordings, reversed keys, stationary lanes and duplicate markers. Each build reproduced 6,109 decisions from 41 earlier wins, 447 puzzle moves and 596 starter turns and pictures. [First build](build.json) · [Installed tests](tests.json) · [Regression checks](regressions.json) · [History](history.json) · [Puzzles](retention.json) · [Starters](stock-comparison.json) · [Revised build](followup/build.json) · [Route tests](followup/routes-tests.json) · [Revised checks](followup/)

## Reproduce the comparisons

Run these commands from this directory in the full checkout. I used Python 3.12.11, NumPy 2.5.5, Pillow 13.0.0, Polars 2.2.0, PyArrow 26.0.1 and the GGA 1.3 practice kit. Set `RUNS` to the practice runs directory containing the SDK packages and source. The [setup script](prepare.py) checks the pinned [previous runner](../target-roles/prepare.py) and applies [this patch](evaluation.patch) to the list of games and movie layout. For the repeat I use [a second patch](rematch.patch) to label the film and archive just the new player. The earlier recordings supply the control and #389. Grading uses the archived organizer requests and pictures. FFmpeg with libx264 is needed for the movies.

```sh
KIT="$RUNS/bar-redraw-20261227/rebuilt/selected/kit"
out=$(mktemp -d)
rematch=edafe6beadc77d981e99c10c572f55fc12d35a30a460185519eff58d4341beb3
transfer=d965df84de3bd9f05f02534448ed9d0ab2f898cf6e09aa871d187380e2df05ab
followup=69c15db8e3c6313fe097095bb4e806c93d1668a82adb926930b585e4f5626d1e
grade() {
    group="$1"
    pin="$2"
    dest="$out/$group"
    if [ "$group" = followup ]
    then
        python -I -B prepare.py transfer .. followup/build.json "$dest" --original "$out/transfer"
    else
        python -I -B prepare.py "$group" .. build.json "$dest"
    fi
    python -I -B "$dest/archive.py" unpack "$group/cameras" "$dest"
    cp "$group/registration.json" "$dest/"
    if [ "$group" = followup ]
    then
        cmp "$group/controls.json" "$dest/controls.json"
    else
        cp "$group/controls.json" "$dest/"
    fi
    python -I -B "$dest/grade.py" "$dest" .. "$KIT" "$dest/results.json" --registration "$pin"
    cmp "$group/results.json" "$dest/results.json"
    python -I -B "$dest/test_circuit.py" "$dest" .. "$KIT"
    python -I -B "$dest/film.py" "$dest" .. "$KIT" "$dest/$group.mp4" --registration "$pin"
}
grade rematch "$rematch"
grade transfer "$transfer"
grade followup "$followup"
python -I -B summary.py . "$rematch" "$transfer" "$followup" > "$out/summary.json"
cmp summary.json "$out/summary.json"
```

### Rebuild the player

Set `RANKED` to the [#389 notebook](../first-moves/README.md#rebuild-and-replay) and `PREVIOUS` to the [#396 notebook](../wall-rules/README.md#rebuild-and-replay). Use a native compiler. I compare the notebook, requests, actions and outcomes. Native binary hashes and timing vary with local builds. The two baseline checks use the 149 original requests from [the earlier road game](../first-moves/known/).

```sh
SOURCE="$RUNS/bar-redraw-20261227/trial/installed"
python -I -B baseline.py .. "$KIT" "$RANKED" > "$out/parent-baseline.json"
python -I -B baseline.py .. "$KIT" "$PREVIOUS" > "$out/previous-baseline.json"
cmp parent-baseline.json "$out/parent-baseline.json"
cmp previous-baseline.json "$out/previous-baseline.json"
python -I -B build.py "$PREVIOUS" "$SOURCE" "$KIT" .. "$out/trial"
cmp build.json "$out/trial/build.json"
book="$out/trial/sdcp-contest.ipynb"
python -I -B test_traffic.py "$out/trial/modules" "$KIT" "$out/traffic-tests.json"
cmp traffic-tests.json "$out/traffic-tests.json"
replay() {
    dest="$out/$1"
    pin="$2"
    python -I -B "$dest/replay.py" "$dest" .. "$KIT" "$RANKED" "$dest/parent-replay.json" --registration "$pin"
    python -I -B "$dest/replay.py" "$dest" .. "$KIT" "$book" "$dest/trial-replay.json" --registration "$pin"
}
replay rematch "$rematch"
replay transfer "$transfer"
python -I -B openings.py "$out/transfer" .. "$out/trial/modules" "$KIT" > "$out/openings.json"
cmp openings.json "$out/openings.json"
python -I -B build.py "$PREVIOUS" "$SOURCE" "$KIT" .. "$out/revised" --routes
cmp followup/build.json "$out/revised/build.json"
python -I -B test_traffic.py "$out/revised/modules" "$KIT" "$out/traffic-revised.json"
cmp followup/traffic-tests.json "$out/traffic-revised.json"
python -I -B test_routes.py "$out/revised/modules" "$KIT" "$out/routes-tests.json"
cmp followup/routes-tests.json "$out/routes-tests.json"
book="$out/revised/sdcp-contest.ipynb"
replay followup "$followup"
```

### Retention

These checks use the [earlier camera archives](../visible-controls/), the [regression suites](../target-roles/regressions.py) and [41 winning runs](../target-roles/history.py). The [starter comparison](stock-comparison.json) uses [stock.py](stock.py) to read the mode and release from #396, then invokes [the starter grader](../unfamiliar-game-coverage/verify_stock.py). Given the [returned control archive](../falling-blocks/bar-redraw/mac-entry-archive.json) and a [fresh starter run](../target-roles/README.md), use `python -B stock.py .. "$CONTROL_ZIP" "$STARTER_RUN" "$out/trial" "$out/stock-comparison.json"`.

```sh
mkdir "$out/archive"
for group in known fresh
do
    dest="$out/archive/$group"
    python -I -B ../visible-controls/prepare.py "$group" .. ../visible-controls/build.json "$dest"
    python -I -B "$dest/archive.py" unpack "../visible-controls/$group/cameras" "$dest"
done
python -I -B ../target-roles/regressions.py .. "$out/trial/modules" "$KIT" "$out/archive" "$out/regressions.json"
book="$out/trial/sdcp-contest.ipynb"
python -I -B ../visible-controls/retention.py .. "$KIT" "$book" "$out/retention.json"
python -I -B ../target-roles/history.py .. "$KIT" "$book" "$out/history.json"
python -I -B ../target-roles/regressions.py .. "$out/revised/modules" "$KIT" "$out/archive" "$out/revised/regressions.json"
python -I -B ../visible-controls/retention.py .. "$KIT" "$out/revised/sdcp-contest.ipynb" "$out/revised/retention.json"
python -I -B ../target-roles/history.py .. "$KIT" "$out/revised/sdcp-contest.ipynb" "$out/revised/history.json"
```

### Run new browser pairs

The commands below require the local Chromium practice runtime. The first two sets test a separate one-key program, pin those observations and then play both notebooks. The repeat reuses the four earlier #389 and one-key recordings generated here. Timing can vary. The archived instructions above verify the original results.

```sh
book="$out/trial/sdcp-contest.ipynb"
for group in rematch transfer
do
    dest="$out/live/$group"
    python -I -B prepare.py "$group" .. build.json "$dest"
    run_circuit() {
        python -I -B "$dest/circuit.py" "$1" "$dest" .. "$KIT" "$SOURCE" "$RANKED" "$book"
    }
    run_circuit prove
    python -I -B "$dest/grade.py" "$dest" .. "$KIT" "$dest/controls.json" --controls
    run_circuit freeze
    pin=$(python -c 'import hashlib,sys; print(hashlib.sha256(open(sys.argv[1],"rb").read()).hexdigest())' "$dest/registration.json")
    run_circuit play
    python -I -B "$dest/grade.py" "$dest" .. "$KIT" "$dest/results.json" --registration "$pin"
done
dest="$out/live/followup"
book="$out/revised/sdcp-contest.ipynb"
python -I -B prepare.py transfer .. followup/build.json "$dest" --original "$out/live/transfer"
run_circuit freeze
pin=$(python -c 'import hashlib,sys; print(hashlib.sha256(open(sys.argv[1],"rb").read()).hexdigest())' "$dest/registration.json")
python -I -B "$dest/circuit.py" play "$dest" .. "$KIT" "$SOURCE" "$RANKED" "$book" --role trial
python -I -B "$dest/grade.py" "$dest" .. "$KIT" "$dest/results.json" --registration "$pin"
```
