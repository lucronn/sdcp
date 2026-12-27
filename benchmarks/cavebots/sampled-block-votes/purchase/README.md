# Read the Cavebots inventory and board together

After the player buys a building, it reads its stone balance to find out whether the purchase went through. A successful debit also triggers a board survey. This notebook takes both readings from the same picture in one JPEG decode. A pending purchase still waits for visible confirmation. [Reader change](reader.patch) · [Conditions registered before timing](protocol.md)

In two ten-minute recordings, the earlier reader opened the JPEG twice on each of 25 purchase decisions. Reading it once cut those decisions’ CPU time by 38.9% on August and 38.7% on November. Both readers returned the original move on all 5,998 turns. The figures below time complete games, including turns without purchases. [Original measurements and affected frames](../build-read-diagnostic.json)

A separate check ran each published notebook’s installed player and native helpers in its own process. Both players reproduced all 5,998 moves. The original inventory pixels and balances matched on all 25 purchases. The selected notebook made 50 decoder calls on those turns and the packaged experiment made 25. [Counts and purchase frames](full-games.json) · [Independent replay](full_games.py)

## What changed over a full recording

| Host and 90-second map | Decision CPU saved | Lower CPU in paired runs | p95 decision CPU, selected → trial |
| --- | ---: | ---: | ---: |
| Mac, July | 2.88% | 8 of 8 | 2.92 → 2.09 ms |
| Mac, November | 3.05% | 8 of 8 | 3.37 → 3.27 ms |
| Ubuntu x86, July | 3.63% | 8 of 8 | 4.70 → 3.49 ms |
| Ubuntu x86, November | 3.69% | 8 of 8 | 5.27 → 5.07 ms |

The packaged notebook passed all 989 installed tests on each host. Both hosts reproduced the same 898 original moves and all 57,792 sampled positions across 172 board surveys. Every timing pair favored the trial. Ubuntu met the 3% target on both maps. Mac fell short on July, so the experiment remains a separate download and the selected practice notebook stays at `confirmed-flight-retry`. [Mac timings](mac-timing.json) · [Ubuntu timings](ubuntu-timing.json) · [Mac tests](mac-tests.txt) · [Ubuntu tests](ubuntu-tests.txt)

On each host, two separate 45-second instances of the January 14 game delivered identical pictures at all 896 frames. The notebooks issued the same 224 moves, excavated 14 blocks, paid for one building and showed 44 seconds of continuous battle. All 223 available previous-input receipts confirmed success. Five Ubuntu receipts landed a single 50 ms frame apart, including four for non-skip inputs. Every Mac receipt landed on the same frame. The organizer returned 0.0 for each run and supplied no raw score. The archived request ledgers for both hosts restored byte-for-byte against the previously published JPEGs. [Mac game](mac-live.json) · [Ubuntu game](ubuntu-live.json) · [Native Ubuntu job](https://github.com/lucronn/sdcp/actions/runs/52032392710)

## Two new four-game circuits

On Mac, the trial played each public starter for 30 seconds on February 3 and 13, using distinct practice seeds. A second notebook process received the exact same organizer requests. Only the trial’s controls reached the game. The selected notebook returned identical controls on **all 1,192 decisions**. The organizer confirmed all 1,184 actions with an available next-turn receipt. No actions were dropped or refused, and neither participant reported an error. Across the two dates, 552 of 596 current pictures and 150 controls differed at the same game time.

Both circuits recorded 168 racing points, 24 maze points, at least 29 seconds in battle in Cavebots, and $600 of in-game earnings in Asteroid Capitalist. The organizer supplied no raw score and wrote 0.0 to each of the eight practice output rows. [Per-game results and seeds](fresh-starters.json) · [Original request hashes, controls and result pictures](https://github.com/lucronn/sdcp/releases/download/cave-purchase-rows/fresh-starter-requests.tar.gz) · [All asset checksums](archives.json)

## Reproduce

From the public checkout, the native comparison builds both experiments from the pinned [selected release](https://github.com/lucronn/sdcp/releases/tag/confirmed-flight-retry), replays both maps in alternating order, and runs the notebooks through separate instances of the organizer game. Use the [organizer requirements](../../../submission-output/public-roster/owned-reader/arm-linux/requirements.txt), Chromium, libjpeg, Zstandard and a C compiler.

```sh
python benchmarks/cavebots/sampled-block-votes/native.py /tmp/cave-purchase --purchase
```

To check the ten-minute purchases, unpack `full-aug-trial.tar.zst` and `full-nov-trial.tar.zst` from the [full-game recordings](https://github.com/lucronn/sdcp/releases/tag/mine-scouting-full-games). Supply the two recording directories that contain `practice.json`.

```sh
python benchmarks/cavebots/sampled-block-votes/purchase/full_games.py \
  /tmp/cave-purchase/base/source /tmp/cave-purchase/trial/installed \
  /tmp/cave-purchase/base/kit AUGUST_RECORDING NOVEMBER_RECORDING
```

The release includes request ledgers for the January map on each host. With the corresponding original camera archive from the [first experiment](https://github.com/lucronn/sdcp/releases/tag/cave-sampled-block-votes), this command restores the pictures, checks each serialized organizer request against its recorded digest and compares the two games. Supply the public organizer kit directory as the final argument.

```sh
python benchmarks/cavebots/sampled-block-votes/purchase/receipts.py restore \
  mac-purchase-receipts.tar.gz cave-votes-mac.tar.gz PUBLIC_KIT
```

For the February circuits, extract `fresh-starter-requests.tar.gz` to a new directory. Running the following checks both notebooks’ outputs against the applied controls, every available previous-input receipt, the picture hashes at each decision and the official practice score files. The archive includes named result pictures and request hashes.

```sh
python benchmarks/cavebots/sampled-block-votes/purchase/starters.py EXTRACTED_DIRECTORY
```

To play the February circuits again, unpack the practice source from the [pictured-hop-player release](https://github.com/lucronn/sdcp/releases/tag/pictured-hop-player) into a separate recorder directory. Install the [paired comparison recorder](../../../submission-output/live-notebook-comparison/install.py) there. Pass an empty output directory, the patched recorder entry, the organizer kit and the two notebooks in this order.

```sh
mkdir -p /tmp/february-starters
python benchmarks/cavebots/sampled-block-votes/purchase/starters.py /tmp/february-starters \
  RECORDER/practice_notebook.py /tmp/cave-purchase/base/kit \
  /tmp/cave-purchase/trial/sdcp-contest.ipynb /tmp/cave-purchase/base/sdcp-contest.ipynb
```
