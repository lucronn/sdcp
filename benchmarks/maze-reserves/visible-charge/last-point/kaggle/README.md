# Playing the version Kaggle saved

Kaggle saved version 1 of the selected contest notebook on its offline CPU. I downloaded it and played the organizer’s four public games and the long maze on Mac. A fresh Ubuntu worker played the byte-identical notebook. Each host reproduced every move, pictured result and decision-image digest from its original release run. [Kaggle save receipt](hosted.json) · [First native runs](https://github.com/lucronn/sdcp/actions/runs/51939974206)

| First rehearsal | Stock moves and matching image digests | Long-maze moves and matching original JPEGs | Highest pictured score |
| --- | ---: | ---: | ---: |
| Mac · 200-second maze | 596 / 596 | 999 / 999 | 192 |
| Ubuntu · 240-second maze | 596 / 596 | 1,199 / 1,199 | 408 |

With one unit of charge left, the player pressed right at 191.6 seconds. The organizer acknowledged it. At 192.0 seconds the next square showed six units of charge. The two pictures below come from the Mac run of the Kaggle download. The white outline marks the player. The orange outline marks the destination. [Mac measurements](mac.json) · [Ubuntu maze measurements](ubuntu-maze.json) · [Watch the earlier release play this turn](https://lucronn.github.io/sdcp/#replay-5bb5759e38408fb6)

![The player moves one square right onto a battery. The original game counter rises from one to six.](pickup.png)

The stock test used the same 30 seconds per game on each host. The game pictures showed 168 racing points, 20 maze points, at least 29 seconds in the CaveBots battle and 540 in asteroid cash. [Ubuntu stock measurements](ubuntu-stock.json) · [Mac acceptance criteria](registration.md) · [Ubuntu acceptance criteria](ubuntu-registration.md)

The Mac’s organizer input timings matched throughout. On Ubuntu’s stock games, 72 inputs executed one game frame earlier and 27 one frame later. On its long maze, 89 executed one frame earlier and 349 one frame later. Across both hosts, 2,843 of 3,380 acknowledgments matched both the receive frame and the execution frame. Each game frame spans 50 ms. [Mac timing counts](mac-receipt-timing.json) · [Ubuntu timing counts and first differences](ubuntu-receipt-timing.json)

Kaggle’s saved copy was 156,843 bytes smaller. The service rewrote the notebook JSON. All 27 cell sources, IDs, types and their order matched. All six native Linux helpers compiled on Kaggle. Running the save produced the expected placeholder Parquet file. The scores above come from organizer practice. The official scoreboard requires a separate competition rerun. [Version check](../../../../submission-output/kaggle-save/check_hosted.py) · [Saved output](hosted-placeholder.parquet)

## Reproduce a rehearsal

The three new archives total 7.0 MB. They hold the new per-turn records, organizer output and pictured scores. Reusing the already published maze footage avoided publishing another 214.9 MB. An independent reconstruction of each host’s new compressed camera matched the original recording byte for byte. [Asset sizes and SHA-256 digests](archives.json) · [Mac reconstruction](mac-reproduced.json) · [Ubuntu reconstruction](ubuntu-reproduced.json)

From the publishing repository root, use Python 3.12 with the [practice dependencies](../../../../submission-output/public-roster/owned-reader/arm-linux/requirements.txt) and `zstd`. The first invocation downloads the public assets over HTTPS without a Kaggle or GitHub account. If they are cached, the check runs offline. Each output directory must be new.

```sh
study=benchmarks/maze-reserves/visible-charge/last-point/kaggle
python3 "$study/reproduce.py" mac ./contest-assets ./mac-rehearsal
python3 "$study/reproduce.py" ubuntu ./contest-assets ./ubuntu-rehearsal
```

The checker reconstructs the version Kaggle returned, checks each new maze JPEG against its own run ledger, restores the exact new camera and recomputes both game reports. The original and new runs have separate ledgers. To play new games on a native Ubuntu worker, dispatch the [rehearsal workflow](../../../../../.github/workflows/hosted-maze-entry.yml). [Public release assets](https://github.com/lucronn/sdcp/releases/tag/maze-last-point-pickup) · [Issue 263](https://github.com/lucronn/sdcp/issues/263)
