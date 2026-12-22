# Ten minutes in the mine

The older notebook entered the mine, waited, and lost its base in **1 minute 34 seconds**. With the same instructions and starting map, the revision dug out **72 blocks**, bought **two generators and a smelter**, and was still playing when the ten-minute run ended. There was no final defeat time to read for its base.

[Play the two games side by side on the tracker](https://lucronn.github.io/sdcp/#milestone-ten-minutes-in-the-mine)

| One ten-minute episode per notebook | Previous | Revision |
| --- | ---: | ---: |
| Game time available | 10:00 | 10:00 |
| Time printed on the defeat screen | 1:34 | Still playing at cutoff |
| Longest stretch showing the battle | 97.4 seconds | 599.0 seconds |
| Excavations verified from pictures | 0 | 72 |
| Paid purchases | 0 | 2 generators, 1 smelter |
| Scheduled turns answered without error | 2,999 / 2,999 | 2,999 / 2,999 |
| Camera frames delivered | 11,996 | 11,996 |
| Organizer raw score / score saved to Parquet | `null` / `0.0` | `null` / `0.0` |

The revised base paid six stone for a generator at 18.0 seconds and another six at 57.2 seconds. At 7:22 it spent five stone on a smelter. The final picture still shows the base, its resources and a construction offer. Both notebooks played the same seed, 1085833148. The earlier battle fit inside a 98-second window. The revision showed at least **501 additional seconds** of battle against that upper bound, clearing the 60-second threshold registered before play. This measures one public practice course. A leaderboard score would require a contest evaluation.

## Which clock counts?

Cavebots rewards the longest single battle. The organizer ran two separate ten-minute episodes with the same anonymous description of the controls and the same seed. I played the two public notebook downloads in order on the same Mac with headless Chromium. The tests use the organizer’s camera and input channel. [Registered comparison](https://github.com/lucronn/sdcp/issues/111) · [Exact wording B](../pictured-mining/cases.json)

The older notebook’s first battle screen appeared at game time 0.8 seconds. The defeat screen first appeared at 98.4 seconds and printed a battle duration of **1:34**. The practice scorer credited **97.4 seconds** because it used the time between the first and last pictures showing the battle HUD. The HUD was still visible in the last picture before the result. The game’s printed clock measures the completed battle. The journal keeps that reading separate from time spent looking at the battle screen. The organizer’s saved Parquet score is reported separately.

The checker reads all four camera images per turn and compares their hashes, action acknowledgments and observed outcomes against the original records. It groups consecutive pictures of the same scene, reads each visible defeat card, and compares the exact resource debits following purchase commands. For the registered 60-second margin it also bounds how long an earlier battle could have lasted between observed menus and result screens, including any unfinished battle. [Scoring code](survival.py) · [Camera and input checks](../pictured-mining/audit.py)

## Check the games

The previous game downloads in 8.3 MB and the revised game in 582.8 MB. The two Zstandard archives contain the original JPEGs, organizer JSON and Parquet, per-turn log and picture index from each notebook. Repeated frames share one stored JPEG and retain every timestamp. The release check downloads both actual contestant notebooks, rebuilds the selected one and reproduces the comparison from the raw games. Use Python 3.12 and Zstandard. From the publishing checkout run

```sh
uv run --no-project --python 3.12 --with Pillow==13.0.0 --with polars==2.2.0 --with numpy==2.5.5 python benchmarks/mining-endurance/check_release.py /tmp/sdcp-mining-endurance
```

[All measurements](results.json) · [Downloads and checksums](archives.json) · [Original games](https://github.com/lucronn/sdcp/releases/tag/mining-survival-evidence) · [Contest notebook](https://github.com/lucronn/sdcp/releases/tag/pictured-mining-controls)

To play new games, use the organizer ZIP from Kaggle, Chromium for Playwright, the published practice source and the two named notebook downloads. Stage the kit with `python benchmarks/pictured-mining/prepare.py /path/to/generalist-gaming-agent.zip /tmp/mining-kit B`. With the source unpacked in `/tmp/mining-source` and the two notebooks saved as `previous.ipynb` and `revised.ipynb`, run from the publishing checkout

```sh
for player in previous revised; do
  python benchmarks/unfamiliar-paddle/play.py /tmp/mining-source /tmp/mining-kit \
    "$player.ipynb" "/tmp/mining-$player" cavebots --minutes 10 --day 2026-08-16 \
    --seed-salt mine-full-shift-aug16 --cave-digs
done
```

Use fresh output directories. The public scorecard records each run’s actual game time, episode wall time and original organizer row. [Pinned practice environment](../submission-output/public-roster/owned-reader/arm-linux/requirements.txt) · [Previous notebook](https://github.com/lucronn/sdcp/releases/tag/pictured-flight-briefs) · [Revised notebook and practice source](https://github.com/lucronn/sdcp/releases/tag/pictured-mining-controls)
