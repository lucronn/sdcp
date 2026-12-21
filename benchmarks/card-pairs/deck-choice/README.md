# A third memory game starts with a choice

The two earlier card games opened at a text button or a board of identical card backs. Daniel’s memory card game opens with six different pictures. Each picture selects a deck. A player must choose one before it can turn over a card. This was the separate Mac selection test for the [frozen card-memory repair](../rejections/). [Test registered before either run](https://github.com/lucronn/sdcp/issues/71#issuecomment-7904472344)

Both notebooks receive the same instruction to choose any deck and find five matching pairs. They start on the original chooser, get a minute at 960 × 800 and use the organizer's normal click controls. The evaluator never chooses a deck. The notebook has access to the delivered pictures and receipts. The scoring uses the recorded screen and actions outside the notebook. [Exact brief, seed salt and file checksums](fixture.json)

## Result

Both players finished the minute with **zero clicks and zero of five pairs**. Each answered all 299 turns. Every one of its 1,196 camera samples showed the original six choices, from 0.05 through 59.8 seconds. All 598 recorded replies replayed exactly. The repair needed to complete the board and beat the installed player. I kept the existing notebook on the Mac. [Seven-second comparison](choosing-a-deck.mp4) · [Original opening picture](deck-repair/opening.jpg) · [Scorecards and selection](results.json) · [Both complete practice runs](https://github.com/lucronn/sdcp/releases/tag/card-memory-deck-choice)

The checker compares every delivered picture to the original chooser and checks every requested control. With no opening click there was no playable board on which either player could have found a pair. [Installed player's record](deck-installed/observations.json) · [Repair's record](deck-repair/observations.json) · [Checker](check.py)

The next player learned to choose a deck, move the game’s hand aside and keep playing when a match fell through another row. It finished in 31.2 seconds here and 38.2 seconds on a fresh shuffle. [Watch what changed](playing/)

## Original game and artwork

Daniel and Bence A. Tóth made the ten-card game. The original implementation is MIT licensed. The card faces by Delapouite and Lorc are from Game-icons.net under CC BY 3.0. The recordings show the original artwork as rendered by the game. [Game and full artist credits](https://github.com/bence-toth/daniel-memory-game/tree/374eda83f4c743aa7d18e57ad78b4271e7ebafab#license) · [Card artwork license](https://creativecommons.org/licenses/by/3.0/)

## Reproduce the practice

Check out the pinned game into a directory called `deck-source`. From its parent directory, run the original [fixture preparer](../prepare.py) with the public competition ZIP and this study's manifest. The preparer checks the organizer and all 70 files before creating the kit.

```sh
python /path/to/card-pairs/prepare.py /path/to/generalist-gaming-agent.zip . /tmp/deck-kit --fixture /path/to/deck-choice/fixture.json
```

Use the [practice recorder](../../unfamiliar-paddle/play.py) with that kit, `board-1`, `--day 2026-12-21`, `--minutes 1` and `--seed-salt covered-pairs-deck-e`.

Download the two original game archives from the release above into one directory. From this directory, run these commands with Python 3.11+, Pillow, NumPy, Polars and FFmpeg.

```sh
python check.py --check --archives /path/to/archives
python ../rejections/replay.py /path/to/archives /tmp/choosing-a-deck.mp4 --story story.json
```
