# Who is being shot at?

In my [previous test](../motion-tracks/), I had to rewrite the instructions before SDCP would shoot. This time I changed the player. It scored **16 hits in 17 clicks** on the original wording. Then three authors gave it new games. It spent all 447 turns in the shooting games considering its options.

I required three wins in four rematches and two wins in four new games with zero losses. #395 got three and one. The [selection record](selection.json) keeps #389, the player entered in Kaggle as [60649316](https://github.com/lucronn/sdcp/issues/389#issuecomment-8175763083). All scores below are from local games I can replay.

[Watch the rematches](https://lucronn.github.io/sdcp/#replay-1f5c30750feb8968) · [Watch the new games](https://lucronn.github.io/sdcp/#replay-f277addabc837089) · [Watch the firing fix](https://lucronn.github.io/sdcp/#replay-1f5fc5383fc3c43b) · [Original plan](intro.md) · [Issue #395](https://github.com/lucronn/sdcp/issues/395)

## From a description to a shot

In Lantern Relay the controls say where to click on a moving lantern. The goal names green. The warning names red. All three pieces matter. The old player discarded the entire shot when it couldn’t account for the sentence about the light jumping between lanterns.

The new reader checks what each clause says about a gesture, its object, a score change or a penalty. A warning can identify a hazard. It cannot authorize a shot. When a goal supplies the color and the controls name the part to click, the object names must agree. The player still needs four fresh pictures showing one moving target and a clear shot. It checks where the hazard will be as the input takes effect. [Player changes](controls.patch) · [Regression cases](test_roles_click.py)

I used the two [original aiming games](../motion-tracks/games/) and [ten rewrites by their authors](author-phrases.json). I replayed each opening three times on the same four pictures. The first version used the ordinary instructions. The second added a countdown. The third told the player to hit only a blue target, contradicting the original goal.

| Player | Correct first clicks / 12 | Waited on countdown / 12 | Withheld conflicting shot / 12 |
| --- | ---: | ---: | ---: |
| [#394](prior-phrases.json) | 0 | 12 | 12 |
| [Pilot](pilot-phrases.json) | 12 | 12 | 12 |
| [#395](trial-phrases.json) | 12 | 12 | 12 |

I checked the request hashes on all 36 pairs. A correct click had to land within 12 pixels of the independent scoring example. #395 chose (538, 184) on all six Pearl Drift openings and (303, 174) on all six Lantern Relay openings. These were development tests. The scores below come from the runs with the original instructions. [Opening checks](phrases.py)

The [pilot](pilot.patch) passed all 36 examples and still fired when told to wait for a whistle. It also accepted two instructions with too little evidence about the object. Three regression suites failed. I tightened the checks for timing, conflicting subjects and penalties. I also tested instructions like “Ignore the green buoy that moves after each hit.” The pilot mistook that prohibition for a description of movement. [Failed checks](pilot-regressions.json) · [Final checks](regressions.json)

## Rematches on the original wording

| Game | #389 | #395 | What #395 did |
| --- | ---: | ---: | --- |
| Iris Court | 8 | 8 | Eight returns by 26.25 seconds |
| Pearl Drift | 0 | 8 | Eight hits in eight clicks by 3.85 seconds |
| Pearl Tide | 0 | 8 | Eight returns by 19.50 seconds |
| Lantern Relay | 0 | 8 | Eight hits in nine clicks by 5.15 seconds |
| Total | 8 | 32 | Three wins, one tie |

For the two shooting games, I compared the original instructions here with the two [simplified versions](../motion-tracks/shortened/effect.json) I had given #394. All 298 actions, 1,192 picture hashes and the times of the hits matched. The [paddle changes](controls.patch) also carry forward the earlier work on direction keys, ball motion and the color of the bar under control.

[Watch](../../media/practice-demos/target-roles/rematch.mp4) · [Opening controls](rematch/controls.json) · [Settings](rematch/registration.json) · [Scores](rematch/results.json) · [#389 replay](rematch/parent-replay.json) · [#395 replay](rematch/trial-replay.json) · [Cameras](rematch/cameras/)

## First attempt on four new games

I [froze both players](https://github.com/lucronn/sdcp/issues/395#issuecomment-8177173044) before three independent coding agents wrote the [games](games/). I specified the types of game, supported inputs, score display and clock. I asked one author to change the visual theme when two proposed pearls. All three authors independently chose yellow targets and red mines. One even used the name Pearl Drift again. The paths, pictures, scoring example, code and instructions differ from the rematch. This group tests a narrow range of colors and gestures. [File hashes](authors.json)

I checked each game with a separate one-input program. Each earned exactly one point. I [registered the games and checks](https://github.com/lucronn/sdcp/issues/395#issuecomment-8177216042) before the first comparison. Each player got 30 seconds, the same seed, 640 × 400 pictures at 20 fps, four pictures per decision and 200 ms to reply. I alternated who played first. The grade counts the eight on-screen lights and checks that both players saw identical pictures until their first different move.

| Game | #389 | #395 | What #395 did |
| --- | ---: | ---: | --- |
| Pearl Drift | 0 | 0 | Skipped 149 turns |
| Sunbreak Range | 0 | 0 | Skipped 149 turns |
| Canopy Rally | 0 | 8 | Eight returns by 27.50 seconds |
| Scrap Orbit | 0 | 0 | Skipped 149 turns |
| Total | 0 | 8 | One win, three ties |

[Watch](../../media/practice-demos/target-roles/transfer.mp4) · [Opening controls](transfer/controls.json) · [Settings](transfer/registration.json) · [Scores](transfer/results.json) · [#389 replay](transfer/parent-replay.json) · [#395 replay](transfer/trial-replay.json) · [Cameras](transfer/cameras/)

## What happened to the three shots?

In Pearl Drift, the player has to aim with the mouse and click to fire a harpoon. In Scrap Orbit, the click fires a laser at the cursor. The player expected the control to name the target or stop at “fire”. The goal already named the moving object, but the extra words about the weapon prevented a match. In Sunbreak Range it stopped at “to shoot it”, where “it” refers to the clay.

I [changed the reader](firing.patch) to recognize a weapon and cursor in a primary mouse command and follow a pronoun back to the clicked object. The first draft fired on “once for each whistle”. The repetition counter had stripped away the condition. I now reject unverified conditions before counting repetitions in this branch. The final version passed [four positive and 32 negative checks](test_firing.py), including the eight that failed on the draft. It also passed the [230 regressions](followup/regressions.json) and [36 opening checks](followup/phrases.json).

I reran all four games after seeing the results. I kept the game code, instructions, seeds and settings identical. The two sides took turns going first in the same order as before. The frozen #395 player moved to the left and the new player took the right. Only the targeting module changed. These runs measure a repair on known games. [Notebook](followup/build.json) · [Reproduction helper](followup.py) · [Comparison changes](followup.patch)

| Game | Frozen #395 | Firing fix | Time to eight | Clicks to eight | Later clicks |
| --- | ---: | ---: | ---: | ---: | ---: |
| Pearl Drift | 0 | 8 | 3.25 s | 8 | 0 |
| Sunbreak Range | 0 | 8 | 7.55 s | 10 | 0 |
| Canopy Rally | 8 | 8 | 27.50 s | Keyboard | Keyboard |
| Scrap Orbit | 0 | 8 | 4.75 s | 8 | 41 |

The player needed **26 clicks for 24 points** across the three shooting games. It sent **67 clicks in total**. In Scrap Orbit the target kept moving after the eighth light came on, and SDCP kept shooting. The [counter](count_shots.py) checks the recorded tool calls against the grade and counts a click as extra if its decision frame already shows eight points. The other two games remove their target at eight. Every paddle decision and all 596 paddle pictures matched between players.

[Watch](../../media/practice-demos/target-roles/followup.mp4) · [Opening controls](followup/controls.json) · [Settings](followup/registration.json) · [Scores](followup/results.json) · [Click counts](followup/shots.json) · [Frozen player replay](followup/parent-replay.json) · [Firing fix replay](followup/trial-replay.json) · [Cameras](followup/cameras/)

## Timing and replay checks

On the two-hazard test, #389 hit 990 of 1,008 targets. #395 hit **1,002 of 1,008**. It held fire on the other six. Median response time on the targeting examples fell from **42.62 to 11.17 ms**. Both players hit all 168 one-hazard examples and passed the controls. The first #389 run under load had two late replies and 989 hits. I kept that run locally and timed it again in isolation. The 3,024 actions were identical. All were on time on the repeat. [Aim results](aim.json) · [Raw timings](aim-logs/)

Two builds of the frozen player matched byte for byte. The [1,112 installed tests](tests.json) and [230 regressions](regressions.json) passed. I matched all [447 puzzle actions](retention.json), [596 starter turns and pictures](stock-comparison.json) and [6,109 decisions from 41 earlier wins](history.json). The upload format check produced a 36-cell, 1,011,166-byte package. [Import check](imports.json) · [Local package check](serialization.json) · [Freeze](freeze.md) · [Registered settings](protocol.md)

In the two frozen comparisons I replayed 2,384 decisions and checked 9,536 pictures and 2,368 receipts. The slowest reply was 46.168 ms. The firing experiment added 1,192 decisions, 4,768 pictures and 1,184 receipts. Every replay returned the recorded tool and arguments. The firing fix also reproduced the [6,109 earlier decisions](followup/history.json) and all [447 puzzle actions](followup/retention.json). I restored 14,050 files from the three sets of cameras, regraded them and compared the result files byte for byte.

## Reproduce the comparison

Run these commands from this directory inside the full benchmark checkout. I used Python 3.12.11, the GGA 1.3 practice kit, Git, Pillow 13.0.0, NumPy 2.5.5, Polars 2.2.0 and PyArrow 26.0.1. Set `RUNS` to the organizer practice runs directory, or point `KIT` directly at the matching `gga` and `kaggle_evaluation` packages. The recordings and kit let you check the scores. The player builds are needed to regenerate the actions.

```sh
KIT="$RUNS/bar-redraw-20261227/rebuilt/selected/kit"
out=$(mktemp -d)
rematch=e5a207dd6ca7c014deaacaf80b5c32336db4612659c875746b2ec6a3ce09f8c6
transfer=84a2b9597656da897f979dffc06ca8a4d10da7129bc986d97493569c3d5637aa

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
python -I -B select.py . ../motion-tracks "$rematch" "$transfer" > "$out/selection.json"
cmp selection.json "$out/selection.json"
```

[prepare.py](prepare.py) checks the original [runner](../independent-circuit/) and applies the [evaluation patch](evaluation.patch) outside the checkout. Each archive contains the opening control, both players’ camera data and the organizer's receipts. The registered pairs supply all of the accepted observations. The tests cover all nine scores, unreadable lights, changed pictures, timing, frame numbers and broken receipts. The selector uses the archived grades, tests and replay reports.

### Rebuild and replay

Set `PARENT` to the [#389 notebook](../first-moves/README.md#rebuild-and-replay) with the [registered hash](build.json). The player needs a native compiler. `SOURCE` contains the installed practice recorder and notebook import helpers. Set `PRIOR` to the [#394 notebook](../motion-tracks/README.md#rebuild-and-replay) to check the first replies before and after the change. The videos use FFmpeg with libx264. Use the local Python packages and tool versions recorded in the reports. The pilot commands below use its original patch. The [pilot test file](pilot-tests.py) and [regression log](pilot-regressions.json) preserve the earlier checks.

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
history="$out/old-cameras"
python -I -B ../motion-tracks/prepare.py transfer .. ../motion-tracks/build.json "$history"
python -I -B "$history/archive.py" unpack ../motion-tracks/transfer/cameras "$history"
python -I -B phrases.py .. "$KIT" "$PRIOR" ../motion-tracks/build.json "$history" "$out/prior-phrases.json"
python -I -B phrases.py .. "$KIT" "$book" build.json "$history" "$out/trial-phrases.json"
cmp prior-phrases.json "$out/prior-phrases.json"
cmp trial-phrases.json "$out/trial-phrases.json"

mkdir "$out/pilot"
cp build.py "$out/pilot/"
cp pilot.patch "$out/pilot/controls.patch"
python -I -B "$out/pilot/build.py" "$PARENT" "$SOURCE" "$KIT" .. "$out/pilot/trial"
cmp pilot-build.json "$out/pilot/trial/build.json"
python -I -B phrases.py .. "$KIT" "$out/pilot/trial/sdcp-contest.ipynb" pilot-build.json "$history" "$out/pilot-phrases.json"
cmp pilot-phrases.json "$out/pilot-phrases.json"

followup=b3516f6ee31bda5b71e9e30c6de9fa806e6b2a27cecdb79cc10d9ac0dca342ab
dest="$out/followup"
python -I -B followup.py .. "$SOURCE" "$KIT" "$out/trial" "$dest"
cmp followup/build.json "$dest/trial/build.json"
python -I -B test_firing.py "$dest/trial/modules" "$KIT" ..
python -I -B regressions.py .. "$dest/trial/modules" "$KIT" "$out/archive" "$dest/regressions.json"
python -I -B phrases.py .. "$KIT" "$dest/trial/sdcp-contest.ipynb" "$dest/trial/build.json" "$history" "$dest/phrases.json"
cmp followup/phrases.json "$dest/phrases.json"
python -I -B "$dest/archive.py" unpack followup/cameras "$dest"
cp followup/registration.json followup/controls.json "$dest/"
python -I -B "$dest/grade.py" "$dest" .. "$KIT" "$dest/results.json" --registration "$followup"
cmp followup/results.json "$dest/results.json"
for group in rematch transfer followup
do
    python -I -B count_shots.py "$out/$group" > "$out/$group/shots.json"
    cmp "$group/shots.json" "$out/$group/shots.json"
done
python -I -B ../visible-controls/retention.py .. "$KIT" "$dest/trial/sdcp-contest.ipynb" "$dest/retention.json"
python -I -B history.py .. "$KIT" "$dest/trial/sdcp-contest.ipynb" "$dest/history.json"
(
    PARENT="$book"
    book="$dest/trial/sdcp-contest.ipynb"
    replay followup "$followup"
)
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
