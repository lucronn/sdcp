# Eight returns from a paddle that used to sit still

The new player beat #389 in all four rematches, **32–0**. I gave them four games written after I froze both notebooks. They tied three. On Pearl Tide, #389 sat through all 149 turns. #394 returned the ball eight times in 19.5 seconds.

I needed three wins in rematches and two wins on new games with zero losses. I got four and one. **#389 stays selected.** I verified the local package for #394. It missed the threshold for a private Kaggle run. [Selection](selection.json) · [Local package](serialization.json)

Kaggle accepted #389 as entry **60649316** on December 29. At 06:32 UTC it was pending. My public **0.164** came from the December 28 entry. [Submission receipt](https://github.com/lucronn/sdcp/issues/389#issuecomment-8175763083)

## Four games written after I froze the players

| Game | #389 | #394 | What happened |
| --- | ---: | ---: | --- |
| Iris Court | 8 | 8 | Both reached eight returns in 26.25 seconds |
| Pearl Drift | 0 | 0 | Both skipped every turn |
| Pearl Tide | 0 | 8 | #394 started moving on the first turn |
| Lantern Relay | 0 | 0 | Both skipped every turn |

The two players picked identical actions on three of the games. In Pearl Tide their views matched through the four pictures that preceded the first move. [Watch the new games](https://lucronn.github.io/sdcp/#replay-fcf2469358fa35e8) · [Scores and timings](transfer/results.json) · [#389 replay](transfer/parent-replay.json) · [#394 replay](transfer/trial-replay.json)

## The rematches

| Game | #389 | #394 | Time to eight for #394 |
| --- | ---: | ---: | ---: |
| Copper Tide | 0 | 8 | 24.30 s |
| Jade Wake | 0 | 8 | 3.25 s |
| Tidekeeper | 0 | 8 | 24.25 s |
| Thorn Orchard | 0 | 8 | 3.25 s |

Eight lights are all I can score. In Jade Wake, SDCP kept shooting after the last one lit. It made 75 clicks in 30 seconds. In Thorn Orchard it stopped at eight clicks. [Watch the rematches](https://lucronn.github.io/sdcp/#replay-2a95527233f5e50a) · [Scores and timings](rematch/results.json) · [#389 replay](rematch/parent-replay.json) · [#394 replay](rematch/trial-replay.json)

## Why did it skip 298 turns?

I kept the players, browser, game code, seeds, play order and clocks fixed. After seeing the scores, I rewrote the two instruction fields for each game. I checked that the pictures matched the originals up to the first different move. I scored all eight runs again and replayed all 1,192 decisions. The selection rule uses the original instructions.

| Game | #389 original → rewrite | #394 original → rewrite | #394 with rewritten instructions |
| --- | ---: | ---: | --- |
| Iris Court | 8 → 8 | 8 → 8 | Same 149 decisions |
| Pearl Drift | 0 → 0 | 0 → 8 | 8 clicks in 3.85 seconds |
| Pearl Tide | 0 → 8 | 8 → 8 | Same 149 decisions |
| Lantern Relay | 0 → 0 | 0 → 8 | 9 clicks in 5.15 seconds |

I then gave #394 the original first four pictures of each aiming game and changed one field at a time. I recorded what the target reader returned inside the player.

| Instructions | Pearl Drift | Lantern Relay |
| --- | --- | --- |
| Both originals | Skip | Skip |
| Rewrite just the controls | Skip | Skip |
| Rewrite just the goal | Skip | Skip |
| Rewrite both | Click yellow at (538, 184) | Click green at (303, 174) |

The first three combinations produced no target in either game. The fourth identified a moving target and marked red as a hazard. Both clicks matched the first move in the corresponding browser run. That locates an error before the player tries to aim.

The rewrite changed several things together. For example, Lantern Relay originally gave the color in the goal and described where to click in the controls. I put “green” in both fields and dropped the count and penalty duration. The next test needs to keep those details and check what happens when the colors disagree. [All eight openings](shortened/fields.json) · [Field test](fields.py) · [Rewritten instructions](wording_control.py) · [Settings](shortened/registration.json) · [Comparison](shortened/effect.json) · [Scores](shortened/results.json) · [#389 replay](shortened/parent-replay.json) · [#394 replay](shortened/trial-replay.json)

## How I tested the instructions

The previous players had repeated all 596 decisions on the last two sets of new games. I held the first four pictures of the most recent games fixed and tried six versions of each set of instructions. I also ran each version with one extra sentence telling the player to wait for a countdown. The recorded openings had no countdown.

| Build | Suitable first move out of 24 | Waited when asked out of 24 |
| --- | ---: | ---: |
| [#393](prior-phrases.json) | 5 | 16 |
| [Pilot](pilot-phrases.json) | 17 | 24 |
| [Intermediate](interim-phrases.json) | 24 | 22 |
| [#394](trial-phrases.json) | 24 | 24 |

For a paddle, I counted a single press or hold on the correct axis. For a shot, I counted a click within 12 pixels of the independent opening example. I used these results during development. Only the paired games measure points. [Test method](phrases.py)

The pilot scored eight points in all four [diagnostic games](pilot.json). I kept the [pilot source](pilot.patch) and [build](pilot-build.json). I then found that a control description mentioning a board or a platform could give the paddle player control of an unrelated game. I tightened that check. In the [next version](interim-build.json), the player failed two waits. It treated “bar.” and “bar” as different words. That left the generic movement routine in charge. Both times it pressed Right. I kept the [intermediate source](interim.patch) and added a check for punctuation.

## How the player uses the pictures

**Paddles.** A direction can belong to a key, a paddle or the wall across the court. SDCP uses the movement instruction to choose the axis and checks where the controlled object actually appears. In Tidekeeper, the original brightness test found a 74 × 9 paddle and a 20 × 3 stripe of sunset. SDCP now checks whether the longer bar keeps the same center and width at a higher brightness cutoff. A second plausible paddle keeps the opening ambiguous. [Paddle tests](test_tracks_paddle.py) · [Original measurements](../motion-evidence/opening.json)

**Aiming.** The player checks what the click is for and which objects can cost a point or disable the controls. It can use repeated references to the same subject across both instructions. In Jade Wake, the most common hue in the center of the target was 110. Green ended at 106. Cyan started at 114. SDCP now checks nearby hues against movement across the pictures. A stationary score display, a second plausible track or a hazard in the shot can rule out the click. [Shot tests](test_tracks_aim.py) · [Changes from #389](controls.patch)

## Aiming speed

| Fixed test | #389 hits | #394 hits | Median time, #389 → #394 | 95th percentile |
| --- | ---: | ---: | ---: | ---: |
| One hazard | 168/168 | 168/168 | 25.70 → 12.67 ms | 29.39 → 26.37 ms |
| Two hazards | 990/1,008 | 1,002/1,008 | 47.34 → 15.67 ms | 69.78 → 23.88 ms |

Each player faced identical pictures. Both passed all 2,352 control cases and avoided every forbidden hit. Both met the 200 ms deadline. These timings include normal variation from other jobs on the same computer. The previous challenger already hit 1,002 targets. This round focused on when the player decides to aim. [Timings and counts](aim.json) · [Both players’ logs](aim-logs/)

## How I measured it

The four games from the [previous comparison](../motion-evidence/README.md) became the rematches. Three independent coding agents wrote [four more games](games/) after the [freeze](https://github.com/lucronn/sdcp/issues/394#issuecomment-8176699211). Their briefs specified the game types, controls, clock and score display. They worked without access to the players. I verified one point from a single input in each of the eight opening tests and published the [new seeds, hashes and play order](https://github.com/lucronn/sdcp/issues/394#issuecomment-8176741889) before the first match.

Each player had 30 seconds per game at 20 frames per second. The organizer’s GGA 1.3 practice runner delivered four 640 × 400 pictures per turn. Each pair started with identical instructions and seed. I checked matching pictures through the first differing response and read the eight score lights on each frame. These two game types share a scoring display. The results cover a narrow range of unfamiliar games.

Across the two registered groups I checked **9,536 pictures**, **2,368 receipts** and **2,384 decisions**. Every decision replayed exactly. The longest response took 39.966 ms against a 200 ms limit. Restoring 8,388 files reproduced both grade reports byte for byte. [Rematch settings](rematch/registration.json) · [New game settings](transfer/registration.json) · [Rematch openings](rematch/controls.json) · [New openings](transfer/controls.json) · [Original files](authors.json)

I built the notebook twice and matched its hash. All 1,112 installed tests and 222 regression tests passed. The player reproduced 447 puzzle decisions, 596 decisions and corresponding camera views from the four starter games, and 5,215 decisions from 35 earlier wins. [Build](build.json) · [Installed checks](tests.json) · [Regression tests](regressions.json) · [Puzzles](retention.json) · [Starter comparison](stock-comparison.json) · [Earlier wins](history.json)

## Reproduce the comparison

Run these commands from this directory inside the full benchmark checkout. I used Python 3.12.11, the GGA 1.3 practice kit, Git, Pillow 13.0.0, NumPy 2.5.5, Polars 2.2.0 and PyArrow 26.0.1. Set `RUNS` to the organizer practice runs directory, or point `KIT` directly at the matching `gga` and `kaggle_evaluation` packages. The recordings and kit let you check the scores. The player builds are needed to regenerate the actions.

```sh
KIT="$RUNS/bar-redraw-20261227/rebuilt/selected/kit"
out=$(mktemp -d)
rematch=d3e108559533b1d14a8c87903e6968e42537ccd25cb793bf6e33e225a021c045
transfer=526886be8099070059c64e15de696cc0ca9d63849408bd8a58461af7740ddf53

restore() {
    group="$1"
    pin="$2"
    dest="$out/$group"
    if [ "$group" = shortened ]
    then
        python -I -B prepare.py transfer .. build.json "$dest"
        python -I -B wording_control.py prepare "$out/transfer" "$dest" .. "$KIT"
    else
        python -I -B prepare.py "$group" .. build.json "$dest"
    fi
    python -I -B "$dest/archive.py" unpack "$group/cameras" "$dest"
    cp "$group/registration.json" "$group/controls.json" "$dest/"
    python -I -B "$dest/grade.py" "$dest" .. "$KIT" "$dest/results.json" --registration "$pin"
    cmp "$group/results.json" "$dest/results.json"
}
restore rematch "$rematch"
restore transfer "$transfer"
shortened=b20451ff28abe762ae5eb51077c7c48cc93dad07d8627e931f5e7b28f040277d
restore shortened "$shortened"
python -I -B wording_control.py compare "$out/transfer" "$out/shortened" .. "$KIT" > "$out/effect.json"
cmp shortened/effect.json "$out/effect.json"
python -I -B "$out/rematch/test_circuit.py" "$out/rematch" .. "$KIT"
python -I -B "$out/transfer/test_circuit.py" "$out/transfer" .. "$KIT"
python -I -B select.py . ../motion-evidence "$rematch" "$transfer" > "$out/selection.json"
cmp selection.json "$out/selection.json"
```

[prepare.py](prepare.py) checks the original [runner](../independent-circuit/) and applies the [evaluation patch](evaluation.patch) outside the checkout. Each archive contains the opening control, both players’ camera data and the organizer's receipts. The registered pairs supply all of the accepted observations. The tests cover all nine scores, unreadable lights, changed pictures, timing, frame numbers and broken receipts. The selector uses the archived grades, tests and replay reports.

### Rebuild and replay

Set `PARENT` to the [#389 notebook](../first-moves/README.md#rebuild-and-replay) with the [registered hash](build.json). The player needs a native compiler. `SOURCE` contains the installed practice recorder and notebook import helpers. Set `PRIOR` to the [#393 notebook](../motion-evidence/README.md#rebuild-and-replay) to check the first replies before and after the change. The videos use FFmpeg with libx264. Use the local Python packages and tool versions recorded in the reports. To reproduce an earlier attempt in a scratch directory, copy build.py and rename pilot.patch or interim.patch to controls.patch. Verify the resulting manifest against pilot-build.json or interim-build.json, then use that notebook and its manifest in phrases.py.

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
    if [ "$1" != shortened ]
    then
        python -I -B "$dest/film.py" "$dest" .. "$KIT" "$dest/comparison.mp4" --registration "$pin"
    fi
}
replay rematch "$rematch"
replay transfer "$transfer"
replay shortened "$shortened"
python -I -B fields.py "$out/transfer" .. "$KIT" "$book" > "$out/fields.json"
cmp shortened/fields.json "$out/fields.json"
history="$out/old-cameras"
python -I -B ../motion-evidence/prepare.py transfer .. ../motion-evidence/build.json "$history"
python -I -B "$history/archive.py" unpack ../motion-evidence/transfer/cameras "$history"
python -I -B phrases.py .. "$KIT" "$PRIOR" ../motion-evidence/build.json "$history" "$out/prior-phrases.json"
python -I -B phrases.py .. "$KIT" "$book" build.json "$history" "$out/trial-phrases.json"
cmp prior-phrases.json "$out/prior-phrases.json"
cmp trial-phrases.json "$out/trial-phrases.json"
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
