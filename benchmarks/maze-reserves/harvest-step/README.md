# One step sooner

I counted 232 flower pickups across five recorded practice boards. The player waited after every one. I wanted to know how much time that cost.

The November 13, 18, 25, 26 and 27 games showed 47, 43, 51, 42 and 49 catches. I counted a catch when the player pressed toward a visible flower, stayed on its tile and gained a nutrient and the expected charge. [Source games](../return-intercept/other-mazes.json) · [Counting method](verify_departure.py)

[Watch the comparison](../../../media/practice-demos/maze-harvest-step/one-step-sooner.mp4) · [Game records](results.json) · [Test plan](protocol.md) · [Issue 321](https://github.com/lucronn/sdcp/issues/321)

## The first catch I changed

At 4.6 seconds on the November 25 maze, SDCP pressed Down to collect a flower. Two tenths of a second later, the game had acknowledged the key and the flower was still there. The current player waited for the nutrient counter. I asked the new player to take its next step.

| Game clock | Current player | New player |
| --- | --- | --- |
| 4.6 s | Down to collect | Down to collect |
| 4.8 s | Wait | Down to move |
| 5.0 s | Down to move | Check the catch |
| 5.2 s | Waiting for the move | On the next square |
| 5.4 s | On the next square | Down again |

I checked the position and both counters. At 5.0 seconds the player stayed on the original square with three nutrients and 49 charge. One square down it had three nutrients and 48 charge. The first 23 replies matched the [current notebook](../../ring-stacking/brief/selection.json). [Original decision picture and first change](prefix.json)

## Which steps qualify

I used a separate build of the selected notebook. The player checks a visible adjacent flower, an unchanged board, the previous key receipt, the clock and a route to the stairs. It checks how far the projected charge will take it, up to the game’s limit of 49. It can leave early when the next square will be clear and another flower is too far away to change the choice. If a flower could affect a tie, only a unique best first move qualifies.

Each reply contains one action. The next picture has to show the catch on the original tile. Then the player checks for the new tile and one charge spent. An unexpected picture or receipt cancels the plan. The rule runs on the first attempt. [Participant change](departure.patch) · [Eight new tests](test_harvest_step.py) · [Build](build.py)

## Where the five seconds went

I played the November 25 practice board for four minutes per game. The score is the floor number multiplied by the number of nutrients. The two Ubuntu players collected 52 each. Getting two floors farther was worth another **104 points**.

| Player | Floor 31 | Highest floor | Nutrients at peak | Peak score |
| --- | ---: | ---: | ---: | ---: |
| Current, Ubuntu | 238.2 s | 31 | 52 | 1,612 |
| Earlier step, Ubuntu | 233.0 s | 33 | 52 | **1,716** |
| Earlier step, Mac | 232.8 s | 33 | 53 | **1,749** |

The first 25 Ubuntu pictures matched byte for byte. Both players sent the same first 703 keys in the same order. I compared the boards whenever the player moved or the counters changed. All 700 of the original states matched. The new player left 0.2 seconds sooner after 26 catches. That accounts for the entire **5.2 seconds** on Ubuntu. It sent another 13 keys in the time left.

On Mac the same 26 early steps worked. There was one additional 0.2-second difference on floor 20. The two players read one wall tile differently for three pictures and the Mac sent a Left sooner. It also caught an extra flower near the end. I used the Ubuntu pair for the film.

Both installations passed 1,039 tests and verified 102 organizer files. Each game drew 4,800 frames. I reproduced all 1,199 replies in each trial and checked the 1,198 following receipts. The final reply has no later picture. Every early step showed the expected catch and landing, **26 of 26 on each host**. [Mac decisions](mac-trace.json) · [Ubuntu decisions](ubuntu-trace.json) · [Ubuntu run](https://github.com/lucronn/sdcp/actions/runs/52104017243)

I used this board to develop the rule. On [four fresh practice boards](fresh-boards.md) I got **one win and three ties**. The player confirmed all 78 early steps. I selected the earlier step after checking the copy I got back from Kaggle. [Release checks](qualification.md) [Measurements](series-results.json) · [Issue 322](https://github.com/lucronn/sdcp/issues/322)

## Other games

I ran the four starter games for 30 seconds each on Mac. All 596 decisions and all 596 pictures matched the current notebook’s hosted copy. Both runs logged zero input timeouts. [Matched runs](mac-stock-results.json) · [Archive](mac-stock-archive.json)

In a separate set of **19,904** recorded requests, **19,896** commands matched. All eight differences came from a single older maze. The strict comparison stopped there. I replayed the entire set and recorded each different reply. The first change was at 18.6 seconds. After a Left to collect a flower, SDCP asked to go down where it previously waited. Only the original player supplied the later pictures in that recording.

| Recordings | Replies compared | Matched |
| --- | ---: | ---: |
| Racing and starters | 15,442 | 15,442 |
| Rings and mixed games | 3,338 | 3,330 |
| Setup instructions | 1,124 | 1,124 |

[Every difference and the matching digests](controls.json) · [Mixed game check](other_controls.py) · [Racing check](../../racing-health/visible-bottom/replay_release.py) · [Setup check](../nearby-exit/instructions.py)

## Reproduce the practice results

Use Python 3.12 with the [organizer requirements](../../submission-output/public-roster/owned-reader/arm-linux/requirements.txt), C and C++ compilers, libjpeg, Git, GitHub CLI, Zstandard and FFmpeg. From this directory use the [selected source archive](https://github.com/lucronn/sdcp/releases/tag/ring-setup-instructions) as `practice-source.tar.gz` and the extracted organizer files in `kit`.

```sh
python -B build.py practice-source.tar.gz kit trial
python -B trace_departure.py selected trial/installed kit selected > first.json
diff -u prefix.json first.json
python -B trace_departure.py mac trial/installed kit macassets > mac.json
diff -u mac-trace.json mac.json
python -B trace_departure.py ubuntu trial/installed kit ubuntuassets > ubuntu.json
diff -u ubuntu-trace.json ubuntu.json
python -B verify_departure.py selected macassets ubuntuassets > measured.json
diff -u results.json measured.json
python -B ../flower-return/mac_stock.py --study . stock-cache > stock.json
diff -u mac-stock-results.json stock.json
python -B show_departure.py selected ubuntuassets one-step-sooner.mp4 > rendered.json
```

The original cameras come from the [selected game archive](../nearby-exit/archives.json) and [trial archive](archives.json). The [film](show_departure.py) uses the Ubuntu cameras. It slows down the first step, compares the arrival clocks floor by floor and ends on the photographed scores. [Frame hashes](film.json) · [Download the notebook, sources and recordings](https://github.com/lucronn/sdcp/releases/tag/maze-harvest-step)
