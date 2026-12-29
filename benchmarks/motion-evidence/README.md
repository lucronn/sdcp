# Why SDCP pressed Right in a game with only Up and Down

I changed how SDCP reads the instructions and follows moving objects. It won all four rematches, **32 points to 5**. On four new games it made exactly the same 596 decisions as #389, right down to the wrong arrow key.

I set the bar at three rematch wins and two new wins with zero losses. I got four and zero. **#389 stays selected.** I checked the local package for #393 and stopped before the private upload. [Selection](selection.json) · [Local package](serialization.json)

Kaggle accepted #389 as entry **60649316** on December 29. At 06:09 UTC it was still pending. My public **0.164** came from the December 28 entry. [Submission receipt](https://github.com/lucronn/sdcp/issues/389#issuecomment-8175763083)

## The rematches

| Game | #389 | #393 | Time to eight for #393 |
| --- | ---: | ---: | ---: |
| Last Light | 5 | 8 | 21.40 s |
| Flare Bay | 0 | 8 | 5.45 s |
| Mesa Rally | 0 | 8 | 24.30 s |
| Abyssal Ping | 0 | 8 | 3.95 s |

The score display stops at eight. SDCP kept firing after it filled the display, making 40 clicks in Flare Bay and 70 in Abyssal Ping. I could verify eight hits in each game. [Watch the rematches](https://lucronn.github.io/sdcp/#replay-66ae6762ea7640ab) · [Scores and timings](rematch/results.json) · [#389 replay](rematch/parent-replay.json) · [#393 replay](rematch/trial-replay.json)

## Four games written after the freeze

| Game | #389 | #393 | What both players did in 149 turns |
| --- | ---: | ---: | --- |
| Copper Tide | 0 | 0 | Sent 32 sequences, starting with Right |
| Jade Wake | 0 | 0 | Skipped every turn |
| Tidekeeper | 0 | 0 | Skipped every turn |
| Thorn Orchard | 0 | 0 | Skipped every turn |

All 596 pictures matched between players in each game. I compared the tool and its arguments on every turn. [Watch the new games](https://lucronn.github.io/sdcp/#replay-e4558fd1ff17f70b) · [Scores and timings](transfer/results.json) · [#389 replay](transfer/parent-replay.json) · [#393 replay](transfer/trial-replay.json)

### What made the first move change?

After scoring the games, I replayed the first four pictures of each one with #393. I changed only the wording. Across 17 trials I recorded the first response and where the relevant functions returned. These trials measure the opening decision. They earn no game points. [Instructions, actions and code locations](opening.json) · [Replay script](opening.py)

- **Copper Tide** says to use Up or Down. SDCP missed the paddle controls and started a generic sequence with Right. Removing “eight times” from the goal made no difference by itself. Neither did removing the sentence about the wall on the right. Removing both produced a 50 ms press of Up.
- **Thorn Orchard** asks the player to pick a flower. Simplifying either the controls or the goal alone left it idle. Simplifying both produced a click at (216, 220).
- **Jade Wake** still got a skip after the shorter instructions identified the target. The most common hue in a 32 × 32 crop around the verified opening click was **110** on a 0–255 scale. Green ended at 106 and cyan started at 114. The four remaining green fragments filled just 15–30% of their boxes. SDCP required 42%.
- **Tidekeeper** still got a skip with explicit paddle controls. In the 400 × 250 view, SDCP found the 74 × 9 paddle and a 20 × 3 stripe of the sunset. It required exactly one paddle. A second brightness cutoff isolated the paddle when I tested it afterwards. During play, SDCP tries that cutoff only when the first pass finds nothing.

## What changed

In Mesa Rally the old player read one row of pixels above its paddle and took a change in brightness for the edge of the court. It predicted a bounce off that edge. In the recording the ball passed straight through. The new player checks for a pair of boundary lines across two pictures, looks for the same contrast at other heights and tests the estimate against the ball’s path. [Paddle tests](test_evidence_paddle.py)

The object in Last Light is called a sun. SDCP used to look for the word “ball” before it would try paddle controls. Now it checks what the game asks it to catch or return. It compares the stated color with the visible object, checks the movement keys, then uses the following pictures to measure the response.

In the two shooting games, the old player gave up when the instructions started with the score or described the target among hazards. SDCP now reads which action earns the point and what to avoid. It checks that the pictures show a single moving target and that its shot will clear any hazards while the input is in transit. [Aiming tests](test_evidence_aim.py) · [Source changes](controls.patch)

### Did changing the words matter?

I held the pictures fixed. I used the two previously recorded opening views and twelve invented object names per view. I checked each click against the recorded successful opening, including its coordinates. Each row has 24 trials.

| Wording | #392 | #393 |
| --- | ---: | ---: |
| Basic request | 24/24 | 24/24 |
| Score first, then how to score | 0/24 | 24/24 |
| Click followed by the purpose | 0/24 | 24/24 |
| Track an object among hazards | 0/24 | 24/24 |

Both players withheld all 144 clicks when I changed the object name or color, added a condition or prohibition, froze the pictures or removed one. The wording tests use repeated variations of two initial views. I scored the eight games separately. [Method](wording.py) · [#392](prior-names.json) · [#393](trial-names.json)

### The four wrong moves

The [first pilot](pilot.json) got 32 points in the four rematches. Then I replayed earlier wins. At frames 300 and 368 on two recordings of the same court, it pressed an arrow where the winning player had waited. The ball had a faint trail in one picture. That was enough to change how it located the center of the ball. I kept that [pilot build](pilot-build.json), [source patch](pilot.patch) and [failed replay](pilot-history.json).

I required evidence of the trail in both pictures before switching to the bright center of the ball. The [second pilot](second.json) got the same eight points in Mesa Rally in 24.3 seconds with 89 movements instead of 94. The other three games also reached eight.

The corrected notebook matched all **4,619 decisions** on 31 earlier winning recordings from 18,476 pictures and 4,588 receipts. The slowest replay with validation took 18.15 ms. [Earlier recordings](history.json) · [#392 control](replay-392.json) · [Regrade and replay](history.py)

I rebuilt the same notebook twice. All 1,112 installed tests and 198 regression tests passed. It reproduced 447 puzzle decisions and 596 decisions and corresponding camera views from the four organizer starters. [Build](build.json) · [Installed checks](tests.json) · [34 suites](regressions.json) · [Puzzles](retention.json) · [Starter comparison](stock-comparison.json)

## Aiming under time pressure

| Test | #389 hits | #393 hits | Median time to aim | 95th percentile |
| --- | ---: | ---: | ---: | ---: |
| One hazard | 168/168 | 168/168 | 29.61 → 9.70 ms | 39.06 → 12.09 ms |
| Two hazards | 990/1,008 | 1,002/1,008 | 48.19 → 11.28 ms | 67.57 → 12.14 ms |

These are matched inputs on a fixed aiming test. Each player passed all 2,352 controls, avoided every prohibited hit and met the 200 ms limit in the accepted runs. The previous experiment already reached 1,002 hits in a similar time. The new work focused on deciding when to use that skill. [Results](aim.json) · [Accepted logs](aim-logs/)

My first #389 two-hazard test overlapped other jobs. It scored 988 with four late responses. I [kept the failed run](late-parent-targets.json.xz) and repeated it with fewer jobs. The 3,024 actions were identical. The longest reply took 198.18 ms on the repeat, close to the deadline.

## How I measured it

I compared two frozen notebooks against each other. The four games from the [previous trial](../motion-roles/README.md) became the rematches. Three independent coding agents wrote [four more games](games/) after the [freeze](https://github.com/lucronn/sdcp/issues/393#issuecomment-8176221294). Their briefs specified the game types and score display. They had no player code or feedback. I verified one point from a single input in each of the eight opening tests and published the [new seeds, hashes and play order](https://github.com/lucronn/sdcp/issues/393#issuecomment-8176274723) before the first match.

Each player had 30 seconds per game at 20 frames per second. The organizer’s GGA 1.3 practice runner delivered four 640 × 400 pictures per turn. Each pair started with the same instructions and seed. I checked matching views through the first differing response and read the eight score lights on each frame. All 16 runs passed on the first attempt. These two game types share a scoring display, so the results cover a narrow range of unfamiliar games.

Across both groups I checked **9,536 pictures**, **2,368 receipts** and **2,384 decisions**. Every decision replayed exactly. The longest response took 27.484 ms against a 200 ms limit. Restoring 7,648 files reproduced both groups’ grade reports byte for byte. [Rematch settings](rematch/registration.json) · [New game settings](transfer/registration.json) · [Rematch openings](rematch/controls.json) · [New openings](transfer/controls.json) · [Original files](authors.json)

## Reproduce the comparison

Run these commands from this directory inside the full benchmark checkout. I used Python 3.12.11, the GGA 1.3 practice kit, Git, Pillow 13.0.0, NumPy 2.5.5, Polars 2.2.0 and PyArrow 26.0.1. Set `RUNS` to the organizer practice runs directory, or point `KIT` directly at the matching `gga` and `kaggle_evaluation` packages. The recordings and kit let you check the scores. The player builds are needed to regenerate the actions.

```sh
KIT="$RUNS/bar-redraw-20261227/rebuilt/selected/kit"
out=$(mktemp -d)
rematch=637c8b514e4b80f66f2709f89ea09514559199a1e0d2e7826844d0bf0bff0ff9
transfer=5dfbb72c7202f5f8d8003122dded43c687865222386e968a28ea940973f3f5ec

restore() {
    group="$1"
    pin="$2"
    dest="$out/$group"
    python -I -B prepare.py "$group" .. build.json "$dest"
    python -I -B "$dest/archive.py" unpack "$group/cameras" "$dest"
    cp "$group/registration.json" "$group/controls.json" "$dest/"
    python -I -B "$dest/grade.py" "$dest" .. "$KIT" "$dest/results.json" --registration "$pin"
    cmp "$group/results.json" "$dest/results.json"
}
restore rematch "$rematch"
restore transfer "$transfer"
python -I -B "$out/rematch/test_circuit.py" "$out/rematch" .. "$KIT"
python -I -B "$out/transfer/test_circuit.py" "$out/transfer" .. "$KIT"
python -I -B select.py . ../motion-roles "$rematch" "$transfer" > "$out/selection.json"
cmp selection.json "$out/selection.json"
```

[prepare.py](prepare.py) checks the original [runner](../independent-circuit/) and applies the [evaluation patch](evaluation.patch) outside the checkout. Each archive contains the opening control, both players’ camera data and the organizer's receipts. The registered pairs supply all of the accepted observations. The tests cover all nine scores, unreadable lights, changed pictures, timing, frame numbers and broken receipts. The selector uses the archived grades, tests and replay reports.

### Rebuild and replay

Set `PARENT` to the [#389 notebook](../first-moves/README.md#rebuild-and-replay) with the [registered hash](build.json). The player needs a native compiler. `SOURCE` contains the installed practice recorder and notebook import helpers. Set `PRIOR` to the [#392 notebook](../motion-roles/README.md#rebuild-and-replay) to verify both wording reports. The videos use FFmpeg with libx264. To examine the first pilot, use a scratch copy of build.py with pilot.patch renamed to controls.patch. Compare its build to pilot-build.json and its history replay to pilot-history.json. The four reported differences made that pilot ineligible.

```sh
SOURCE="$RUNS/bar-redraw-20261227/trial/installed"
python -I -B build.py "$PARENT" "$SOURCE" "$KIT" .. "$out/trial"
cmp build.json "$out/trial/build.json"
book="$out/trial/sdcp-contest.ipynb"
mkdir -p "$out/archive"
for setname in known fresh
do
    dest="$out/archive/$setname"
    python -I -B ../visible-controls/prepare.py "$setname" .. ../visible-controls/build.json "$dest"
    python -I -B "$dest/archive.py" unpack "../visible-controls/$setname/cameras" "$dest"
done
python -I -B regressions.py .. "$out/trial/modules" "$KIT" "$out/archive" "$out/regressions.json"
python -I -B ../visible-controls/retention.py .. "$KIT" "$book" "$out/retention.json"

python -I -B history.py .. "$KIT" "$book" "$out/history.json"

replay() {
    dest="$out/$1"
    pin="$2"
    python -I -B "$dest/replay.py" "$dest" .. "$KIT" "$PARENT" "$dest/parent-replay.json" --registration "$pin"
    python -I -B "$dest/replay.py" "$dest" .. "$KIT" "$book" "$dest/trial-replay.json" --registration "$pin"
    python -I -B "$dest/film.py" "$dest" .. "$KIT" "$dest/comparison.mp4" --registration "$pin"
}
replay rematch "$rematch"
replay transfer "$transfer"
python -I -B wording.py .. "$KIT" "$PRIOR" ../motion-roles/build.json "$out/prior-names.json"
python -I -B wording.py .. "$KIT" "$book" build.json "$out/trial-names.json"
python -I -B opening.py .. "$KIT" "$book" "$out/transfer" "$out/opening.json"
cmp opening.json "$out/opening.json"
```

Compare the per-game requests, tools and arguments. Native binary hashes can vary with the compiler. The recordings use Playwright 1.60.0 and Chrome 148.0.7778.96. To run a new browser comparison, use an empty output folder and generate a new registration after the opening checks. Each recording has its own timings.

```sh
play="$out/new"
python -I -B prepare.py transfer .. build.json "$play"
python -I -B "$play/circuit.py" prove "$play" .. "$KIT" "$SOURCE" "$PARENT" "$book"
python -I -B "$play/grade.py" "$play" .. "$KIT" "$play/controls.json" --controls
python -I -B "$play/circuit.py" freeze "$play" .. "$KIT" "$SOURCE" "$PARENT" "$book"
pin=$(python -c 'import hashlib,sys; print(hashlib.sha256(open(sys.argv[1],"rb").read()).hexdigest())' "$play/registration.json")
python -I -B "$play/circuit.py" play "$play" .. "$KIT" "$SOURCE" "$PARENT" "$book"
python -I -B "$play/grade.py" "$play" .. "$KIT" "$play/results.json" --registration "$pin"
```

### Recheck the aim measurements

Each compressed report contains the original picture hashes, geometry and responses. Regrade them on the same Python and Pillow versions.

```sh
for log in aim-logs/*.json.xz
do
    xz -dc "$log" > "$out/$(basename "$log" .xz)"
done
python -I -B ../motion-controls/aim_check.py .. ../first-moves/build.json build.json "$out" "$out/aim.json"
cmp aim.json "$out/aim.json"
```

To collect new timings, run the two commands below sequentially for each build. Use the parent’s build directory in place of `$out/trial` for the other half of the pair and keep the outputs separate. The [starter comparison](../motion-controls/stock.py) uses the organizer's four-game practice output and the [scored notebook archive](../falling-blocks/bar-redraw/mac-entry-archive.json). It reads the original release and build mode from the parent manifest, then runs the existing [comparison](../unfamiliar-game-coverage/verify_stock.py).

```sh
python -I -B ../clear-shots/trials.py "$out/trial" "$KIT" .. "$out/shots.json" --seed 8329476325965810877
python -I -B ../hazard-colors/trials.py "$out/trial" "$KIT" .. "$out/targets.json" --seed 7089810177980130170
```
