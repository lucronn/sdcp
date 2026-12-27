# Three rings to start, five to finish

I told the player the board showed three disks, asked it to set up five, and warned it against moving two together. The practice player took all three numbers as instructions for the stack size. It spent a minute making up its mind and made no moves.

I changed how it reads the sentence around each number. It now treats “the board shows 3 disks” as a description, “until there are five disks” as the target and “never move two disks together” as a rule for each move. Before the first lift, it checks the stack after each click on the plus button. [Reader change](context.patch) · [Regression tests](test_ring_instructions.py) · [All three recordings on one clock](../../../media/practice-demos/ring-setup-instructions/three-boards.mp4)

## Six pairs of games

Each row below ran on Mac and Ubuntu. In each pair both notebooks started with the same picture, instructions, seed and time allowance. The previous practice notebook waited through all six games. The updated notebook finished every one in the minimum number of moves. The times below are the first pictures showing every ring on the rightmost peg.

| Instructions in addition to the transfer rules | Target | Setup clicks | Legal drops | Mac | Ubuntu |
| --- | ---: | ---: | ---: | ---: | ---: |
| Never lift two together | 3 | 0 | 7 | 10.9 s | 10.9 s |
| The board starts with three, set up four | 4 | 1 | 15 | 24.1 s | 24.1 s |
| The board shows three, set up five, never move two together | 5 | 2 | 31 | 50.1 s | 50.1 s |

The first Mac five-ring trial ran out of disk space and lost its temporary pictures. I kept the error log, fixed the recorder to retain incomplete runs in place and registered a replacement before playing again. The table uses that replacement and all eleven other first attempts. [What happened and how I reran it](interruption.md)

The updated player returned all **1,124** scheduled decisions in the six complete trials. The organizer acknowledged all **1,118** that had a following observation. I checked the plus symbol under each setup click, the new ring in the next pictures and all **106** legal drops. The six final replies have no following observation. Each pair used the [original game](../stage.py) through the practice organizer with its title withheld. The video freezes each board when solved. [Registration](protocol.md) · [Exact wording](cases.json) · [Frame and command records](results.json) · [Film sources](film.json) · [Ubuntu jobs](https://github.com/lucronn/sdcp/actions/runs/52085327959)

The [previous contest download](../../racing-health/visible-bottom/selection.json) and the [previous practice player](../requested-count/package.json) are different notebooks. I replayed the previous contest download on each new camera until its first different action. It matched all 526 actions on the default and four-ring boards. On both five-ring boards it pressed Space to lift a ring at frame 4. The new player clicked the plus button to change the size. I stopped that comparison at the differing command. [Original contest download replay](prefix.json)

## Which notebook I checked

I built the new package from the larger-ring practice source and included the [tested racing tables and reader preparation](../../racing-health/diagonal-tables/README.md). Its agent module matches the earlier timing experiment byte for byte. I tested the combined package on both platforms. All **1,031 tests** passed. The development build passed **1,013 tests** in staging and again after installation. [Build](build.py) · [Package](package.json) · [Development checks](development.json) · [Download](https://github.com/lucronn/sdcp/releases/tag/ring-setup-instructions)

Kaggle completed private version 1 on CPU with Internet disabled. I compared all 31 cells, verified seven compiled libraries and checked the ordinary save's single placeholder row. I replayed the recorded practice requests on Mac using the downloaded notebook. It matched **19,904 of 19,904** recorded commands. These are practice results. [Selected notebook](selection.json) · [Kaggle receipt](hosted.json) · [Upload settings](serialization.json) · [Offline replay](preflight.json) · [Tracking issue](https://github.com/lucronn/sdcp/issues/312)

| Recordings | Commands matched |
| --- | ---: |
| [Five ten-minute races and three public games](returned-racing.json) | 15,442 |
| [Four earlier small stacks and four starter games](returned-controls.json) | 1,492 |
| [Five and six rings on both hosts](returned-controls.json) | 1,846 |
| [The six new trials](results.json) | 1,124 |

## The selected notebook in four public games

I ran Kaggle’s returned copy on the Mac and the public download on Ubuntu. Each participant played a 30-second round of each starter game in sequence. I used the same date and seed as the [previous release](../../racing-health/visible-bottom/entry-archives.json) and compared pictures, commands, delivery records and pictured results separately on each host. The Ubuntu workflow also installed the public download from the registry. It verified the organizer’s 102 files and built all seven native libraries in both supported save layouts. [Ubuntu workflow](https://github.com/lucronn/sdcp/actions/runs/52086339106) · [Mac recording](mac-archive.json) · [Ubuntu recording](entry-archive.json) · [Results and timings](entry.json)

All 596 scheduled decisions arrived on each host. All 592 decisions with a subsequent observation on each host had a valid receipt. There were zero input timeouts. All 1,192 decision pictures and commands matched the corresponding practice run from the previous release on the same platform.

| Game | Mac | Ubuntu |
| --- | ---: | ---: |
| Off Line | 168 points | 168 points |
| Blarglike | 9 points | 9 points |
| Cavebots | At least 29 seconds | At least 29 seconds |
| Asteroid Capitalist | 590 game dollars | 570 game dollars |

The first racing reply arrived sooner in these runs. The median across the 149 replies moved in opposite directions on the two machines. Each time covers request preparation through the reply. I was running additional checks on the Mac during play. These figures describe one round per build per host. The [repeated startup study](../../racing-health/diagonal-tables/README.md) measures launch time and first replies separately.

| Racing reply | Previous Mac | Current Mac | Previous Ubuntu | Current Ubuntu |
| --- | ---: | ---: | ---: | ---: |
| First | 11.40 ms | 6.49 ms | 30.13 ms | 9.50 ms |
| Median | 3.01 ms | 4.12 ms | 6.30 ms | 5.35 ms |
| 95th percentile | 6.98 ms | 9.53 ms | 7.29 ms | 6.21 ms |

I verified the selected notebook against Kaggle again and rehearsed the official client request for version 1 and `submission.parquet`. The rehearsal intercepted the request locally before sending. [Rehearsal receipt](handoff.json)

Run `python3 -B entry.py records > entry-check.json` and `cmp entry.json entry-check.json` to repeat the comparison. The verifier downloads any missing archives and checks their hashes before reading the turns.

## Reproduce the checks

Use Python 3.12 with the [practice dependencies](../../submission-output/public-roster/owned-reader/arm-linux/requirements.txt). From this directory, set `KIT` to the [pinned organizer kit](../../submission-output/public-roster/hosted-linux/inputs.json), `ORIGINAL` to the earlier [contest notebook](https://github.com/lucronn/sdcp/releases/download/visible-racing-bottom/sdcp-contest.ipynb), and `READER` to the directory extracted from its [source archive](https://github.com/lucronn/sdcp/releases/download/visible-racing-bottom/practice-source.tar.gz). The following checks restore the private download from the release and require its byte count and digest to agree with the captured version. The independent scorer verifies all pictures and replies against the [archives](archives.json).

```sh
gh release download ring-setup-instructions -R lucronn/sdcp -D records
python3 -B - <<'PY'
from pathlib import Path
from runpy import run_path
import json
restore = run_path("../../maze-reserves/visible-charge/last-point/kaggle/records.py")["restore_notebook"]
restore(Path("records/sdcp-contest.ipynb"), json.loads(Path("hosted.json").read_bytes()), Path("returned.ipynb"))
PY
python3 -B verify_pairs.py records "$KIT" --returned returned.ipynb "$READER" > checked.json
cmp results.json checked.json
python3 -B prefix.py records "$ORIGINAL" "$READER" "$KIT" > prefix-check.json
cmp prefix.json prefix-check.json
python3 -B three_boards.py records/ubuntu-instructions.zip boards.mp4 > frames.json
```

The movie uses FFmpeg and the [project fonts](../../../site/fonts/). To check earlier commands, download the [prior recordings](../requested-count/README.md#reproduce) into `earlier`, including both Mac archives used by the original controls. Restore the mixed roster camera as `MIXED` and the [racing observer](../../racing-health/stripe-followup/finish.md#reproduce-the-check) as `RACE_READER`. The racing observer has its own checksum.

```sh
python3 -B replay.py returned.ipynb "$READER" "$KIT" earlier "$MIXED" earlier > controls-check.json
cmp returned-controls.json controls-check.json
python3 -B ../../racing-health/visible-bottom/replay_release.py returned.ipynb "$RACE_READER" "$KIT" > racing-check.json
cmp returned-racing.json racing-check.json
python3 -B build.py earlier/practice-source.tar.gz "$KIT" rebuilt
cmp records/sdcp-contest.ipynb rebuilt/sdcp-contest.ipynb
```

For new games install Playwright Chromium and run `python3 -Bu play_pairs.py fresh default four five`. The [workflow](../../../.github/workflows/practice-ring-instructions.yml) runs each pair on its own Ubuntu worker.
