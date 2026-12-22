# One notebook, four public games

I ran the released contest notebook for 30 seconds in each game from Kaggle’s public practice kit. The replay puts the four separate games on the same clock. [Watch all four](four-games.mp4) · [Jump to the first generator purchase](four-games.mp4#t=13.2) · [Jump to the results](four-games.mp4#t=30)

| Game | What the game showed |
| --- | --- |
| Off Line | 169 points on the road |
| Blarglike | Floor 4 with 5 nutrients, worth 20 points |
| Cavebots | Two generator purchases and at least 29 whole seconds of survival |
| Asteroid Capitalist | $540 earned in one flight |

The notebook answered all 596 scheduled turns. Every decision picture and every control matched the earlier test of this release. The practice gateway supplied no raw score and wrote 0.0 for each game. The table reports what could be verified from the game screens. [Per-game measurements](results.json) · [Earlier test](../../pictured-minefield/pennant-portability/stock/) · [Kaggle competition](https://www.kaggle.com/competitions/generalist-gaming-agent)

The replay uses all 2,384 delivered pictures in order, including repeats. The first picture in each game arrived at 0.05 seconds and the last at 29.80. The four seconds at the end show the results. Scores beside the playfields use the most recent decision picture. The generator count advances when the game shows the stone was spent. [Original pictures and organizer receipts, 242 MB](https://github.com/lucronn/sdcp/releases/download/pictured-minefield-flags/four-public-games-original-pictures.tar.gz) · [Notebook used in this recording](https://github.com/lucronn/sdcp/releases/tag/pictured-minefield-flags)

## Check the replay

The archive’s SHA-256 is `59e29e3d400c6d6dbbb5c0f50007ad882438485fc62c2d5a1bf7a638b0d27e24`. Extract it and run the following from the repository root with Pillow and Polars installed. The checker verifies every picture against its digest, each group of four pictures against the original turn receipt, and every decision against the earlier release test. To render the film again, supply `--movie replay.mp4` with FFmpeg installed.

```sh
tar -xzf four-public-games-original-pictures.tar.gz
python benchmarks/four-games/released-notebook/replay.py four-public-games
```
