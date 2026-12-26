# The puzzle notebook Kaggle returned

Kaggle completed private CPU version 1 of the selected release with the competition input attached and internet disabled. I compared all 27 returned cell IDs, types and sources with the frozen notebook. The server serialized the same cells differently. The returned file is 1,046,113 bytes, with SHA-256 `5bb103b1d72262c9f5dfd6ea98761cc7cf695e3175c5dfe289f45b91eb99aedf`. Kaggle’s saved output contains its usual one-row placeholder. [Hosting receipt](hosted.json) · [Original selection](../) · [Verified returned libraries](readers.json)

## A fresh 90-second Linux game

Both notebooks solved the fresh Linux puzzle in **39.0 seconds with the same 97 moves**. Each received its second camera update at frame 8. All fresh-game checks passed. The organizer ran each notebook from its own serialized file and rebuilt its libraries locally. The independent tile reader checked the original JPEGs, inferred each legal swap from adjacent pictures and matched each swap to an accepted arrow. A separate solved reference supplied the digit labels. [Watch the paired cameras](https://lucronn.github.io/sdcp/#replay-0f553f9c9f1d6177) · [Original games](https://github.com/lucronn/sdcp/releases/download/fifteen-prepared-opening/ubuntu-kaggle-v1-fifteen.tar.gz) · [Individual checks](live.json)

| Shuffle 631784 | Selected release | Download from Kaggle |
| --- | ---: | ---: |
| First reply, including organizer transport | 101.3 ms | 98.8 ms |
| First three decision frames | 4, 8, 12 | 4, 8, 12 |
| Decisions returned | 449 | 449 |
| Pictures delivered | 1,796 | 1,796 |
| Verified legal swaps | 97 | 97 |
| Solved picture first seen | 39.0 s | 39.0 s |

On 448 subsequent turns, both organizers confirmed the same command and reported the same receive and execution frames. Opening latency is a single observation per notebook. Both scores here come from rendered puzzle states.

## Replaying the libraries Kaggle built

A separate Ubuntu process installed all 25 participant modules from the returned notebook and the six unmodified ELF files downloaded from the private run. The public replay restores the entire organizer request including current JPEG, recent pictures, history, timing, controls and instruction text. The original byte count and digest must match before predict is called. It checks each resulting tool and its arguments. All six libraries loaded in the final compatibility check. The only helper mapped during the puzzle games was the saved mask library. [Per-game process mappings](replay.json) · [Exact decisions](https://github.com/lucronn/sdcp/releases/download/fifteen-prepared-opening/kaggle-v1-fifteen-replay.tar.gz) · [Native library bundle](https://github.com/lucronn/sdcp/releases/download/fifteen-prepared-opening/kaggle-v1-native-readers.tar.gz)

| Original Ubuntu recording | Matching decisions | Verified camera frames | Arrow presses | Original pictured finish |
| --- | ---: | ---: | ---: | ---: |
| gap-a | 449 | 1,796 | 97 | 39.0 s |
| gap-b | 449 | 1,796 | 97 | 39.0 s |
| tile | 449 | 1,796 | 73 | 29.4 s |
| fresh | 449 | 1,796 | 61 | 24.6 s |

Gap A and B are independent original organizer runs on one shuffle. Tile and Fresh add two distinct shuffles. These are replays of measured game inputs. The fresh-game table above measures a running organizer.

## Four public starter games

On the four public starter games, the Mac run matched **596/596 controls**, **596/596 pictures** and **591/592** input acknowledgments on the same frame. One Cavebots click landed one frame later (50 ms). The organizer ran each game for 30 seconds. The last move in each has no subsequent observation with a receipt. [Scores and per-frame differences](mac-stock.json) · [Saved player's original circuit](https://github.com/lucronn/sdcp/releases/download/fifteen-prepared-opening/mac-kaggle-v1-stock.tar.gz) · [Selected player's original circuit](https://github.com/lucronn/sdcp/releases/download/fifteen-prepared-opening/mac-stock.tar.gz)

## Reproduce

Use Python 3.12, the [pinned organizer requirements](../../../../submission-output/public-roster/owned-reader/arm-linux/requirements.txt), Playwright Chromium for live games and native x86-64 Ubuntu for the saved shared objects. From this directory in a checkout of the public repository:

    python verify.py replay /tmp/fifteen-saved-replay
    python verify.py live /tmp/fifteen-new-game
    python verify.py rescore /tmp/fifteen-original-pair

The rescore command downloads the two original games, verifies the capture archive and reconstructs the published scorecard. The replay and live commands rebuild the byte-identical returned notebook from the publicly released file and the hosted receipt. The Mac circuit can take the original download directly:

    python starter.py PROJECT KIT /tmp/fifteen-starters /tmp/fifteen-cache --returned-notebook RETURNED.ipynb

`PROJECT` is the selected practice source containing `practice_notebook.py`. `KIT` is the pinned public organizer. [File sizes and digests](evidence.json) · [Native jobs](https://github.com/lucronn/sdcp/actions/runs/51982760005) · [Registration and outcome](https://github.com/lucronn/sdcp/issues/277)
