# When Snake’s controls change between games

Each notebook stayed running for three 30-second games. Both collected **9 apples** using arrows. I switched to letter keys for game two and reassigned all four in game three. The previous download collected **zero apples in both**. The new download collected **12, then 8**. [Watch the two letter layouts](https://lucronn.github.io/sdcp/#replay-2e8323d97f7ef35a) · [Original timing and food records](control-games.json)

| Game in order | Documented keys | Previous apples | New apples |
| --- | --- | ---: | ---: |
| 1 | Arrows | 9 | 9 |
| 2 | N turns down | 0 | 12 |
| 3 | V turns down | 0 | 8 |

On the first letter layout, the game accepted **N** at 2.05 seconds and the snake turned down at 2.40. On the second, it accepted **V** at 2.05 seconds and turned down at 2.40. The keys, game clock and before-and-after pictures come from the organizer. The comparison shows the opening three game seconds at ordinary speed, then advances six game frames at a time. Each pickup required head contact with the old food, a new food location and visible growth. All three games in each circuit kept the same notebook listener. All 447 candidate decisions arrived. [Registered comparison](registration.md) · [Key and game setup](circuit.py) · [Pinned original Snake game](https://gist.github.com/straker/ff00b4b49669ad3dec890306d348adc4)

## What the download passed

On the four public games, all 596 decisions and their pictures matched the previous release on both Mac and Ubuntu. Kaggle completed a private offline CPU save. On native Ubuntu, the returned notebook also matched all 6,418 previous replies on each of two 32-episode practice orders. Both supported Ubuntu save layouts produced the expected Parquet placeholder. The installed source passed 906 tests. The rehearsal uses public and practice recordings in both orders. [Mac stock games](mac-stock.json) · [Ubuntu stock games and saves](ubuntu-stock.json) · [Private Kaggle save](hosted.json) · [Recorded decisions and release checks](qualification.json) · [Ubuntu stock run](https://github.com/lucronn/sdcp/actions/runs/51901088708) · [Ubuntu episode-order run](https://github.com/lucronn/sdcp/actions/runs/51901180429)

On the preceding two ten-minute Snake recordings, reading only the board’s 28 required rows after calibration reduced full-player decision CPU by 38.0–50.5% across the two boards and two hosts. [CPU, original cameras and pixel comparisons](../)

The first Ubuntu replay job stopped before game one when GitHub returned HTTP 403 for the public notebook download. The second attempt fetched the same bytes and finished both orders. [First attempt](https://github.com/lucronn/sdcp/actions/runs/51901180429/attempts/1) · [Completed attempt](https://github.com/lucronn/sdcp/actions/runs/51901180429/attempts/2)

## Reproduce the results

A fresh workspace and the normal practice project both installed the public download. The normal command then played the final letter layout again. All 149 decisions and their pictures matched the qualifying game. [Installation receipt](installed-entry.json) · [Original practice records](installed-entry.tar.gz)

Download the previous and new releases into separate directories. Run `python verify.py PREVIOUS_DIRECTORY NEW_DIRECTORY` with the practice environment. The verifier uses the original control packets, camera pictures, Parquet files and both hosts’ decision logs. For an offline check, pass the pinned original Snake HTML using `--asset PATH`. [Previous download](https://github.com/lucronn/sdcp/releases/tag/prepared-game-rules) · [Selected release and original archives](https://github.com/lucronn/sdcp/releases/tag/snake-selected-camera-rows) · [File checksums](archives.json) · [Issue 249](https://github.com/lucronn/sdcp/issues/249)
