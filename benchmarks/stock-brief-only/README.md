# Playing the four public games without their names

The organizer gives public games three optional labels: title, game ID and genre. With `--withhold-game-labels`, the practice runner removes those three fields before sending an observation. The same notebook still sees the game screen, the written objective and controls. Text painted inside a game remains visible.

## Try it

Extract the practice source and use the released notebook with the organizer's dataset directory or downloaded competition ZIP. With the practice dependencies installed, run:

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
