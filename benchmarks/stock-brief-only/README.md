# Playing the four public games without their names

The organizer gives public games three optional labels: title, game ID and genre. With `--withhold-game-labels`, the practice runner removes those three fields before sending an observation. The same notebook still sees the game screen, the written objective and controls. Text painted inside a game remains visible.

## Results

Across two seeds, **1,192 of 1,192 moves matched**, including their parameters. All 1,192 decision pictures and the recent picture strips matched too. The wire records show the three public labels on every named turn and none on any withheld turn. Each run drew all 600 frames and received all 149 decisions in 30 game seconds.

| Game | Mac, July 23 | Ubuntu, January 19 |
| --- | ---: | ---: |
| Off Line | 171 points | 171 points |
| Blarglike | 20 points | 18 points |
| Cavebots | At least 29 seconds on the battle clock | At least 29 seconds on the battle clock |
| Asteroid Capitalist | $540 | $450 |

Each cell is the outcome for both arms on that host. The dates are the game's practice clock. These are public practice results. The ten-minute qualification is tracked separately. [Watch the four-game replay](with-and-without-names.mp4#t=0.6) · [Mac comparison](mac.json) · [Ubuntu comparison](linux.json) · [Ten-minute qualification](https://github.com/lucronn/sdcp/issues/94)

The initial macOS setup attempt stopped after exceeding its intended game duration. The recorder now sets the 30-second limit before importing the organizer. Both completed pairs used the corrected setup. [Setup record](https://github.com/lucronn/sdcp/issues/138#issuecomment-7960038377)

## Try it

Download the [practice source and notebook](https://github.com/lucronn/sdcp/releases/tag/stock-practice-labels). Extract the source and use the notebook with the organizer's dataset directory or downloaded competition ZIP. With the practice dependencies installed, run:

```sh
python practice_notebook.py sdcp-contest.ipynb run-withheld \
  --official /path/to/generalist-gaming-agent.zip --games all --minutes .5 \
  --practice-date 2026-07-23 --withhold-game-labels
```

To run the ordinary comparison, choose a fresh output directory and omit `--withhold-game-labels`. The game and circuit receipts record `practice_game_labels: withheld` when the flag is enabled. The flag also accepts a single game or a comma-separated roster through `--games`.

## Reproduce the measurements

[Registered game order, seeds and acceptance criteria](registration.md) · [Pinned notebook and practice runner](inputs.json) · [Linux workflow](../../.github/workflows/stock-game-labels.yml)

From this directory in the public repository, run `python stage.py /tmp/stock/staged`. On macOS, play `named` then `withheld` with `python play.py /tmp/stock/staged /tmp/stock/mac/ARM ARM 2026-07-23 --pictures`, replacing both instances of `ARM` each time. On Linux, play `withheld` then `named` with `python play.py /tmp/stock/staged /tmp/stock/linux/ARM ARM 2027-01-19 --salt withheld-january-19 --cached`. The recorder reads the actual serialized request at the gateway transport, matches original JPEGs by SHA-256 and preserves the organizer receipts. Each arm launches the ordinary notebook CLI in a fresh process.

Read a raw pair with `python compare.py /tmp/stock/mac mac --raw` or `python compare.py /tmp/stock/linux linux --raw`. To build the downloadable source from its pinned parent, run `python package.py /path/to/original/practice-source.tar.gz /tmp/new-practice-source.tar.gz`.

Extract `comparison-records.tar.zst` and run `python compare.py /path/to/records/mac mac` and `python compare.py /path/to/records/linux linux` to recompute both published JSON reports. Extract `decision-cameras.tar.zst` and run `python film.py /path/to/cameras output.mp4` to render the Mac replay. The 119.2-second film uses 596 original decision pictures per side at five decisions per second. [Assets and SHA-256 checksums](downloads.json)
