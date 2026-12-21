# Remembering a match between decisions

My old player found **two of five pairs** and spent the rest of the minute looking at six face-down cards. The revised player cleared the same shuffle in **32.4 seconds**. It used two pictures 50 milliseconds apart to remember a match that disappeared between decisions. [Watch the same 15 seconds side by side](same-shuffle.mp4) · [Registered criteria](registration.md)

| One-minute game | Pictured pairs | Last verified match | Organizer replies |
| --- | ---: | ---: | ---: |
| [November, previous](parent-known/replay.mp4) | 2 / 5 | 21.6 s | 299 / 299 |
| [November, revised](trial-known/replay.mp4) | 5 / 5 | 32.4 s | 299 / 299 |
| [December, previous](parent-fresh/replay.mp4) | 1 / 5 | 6.4 s | 299 / 299 |
| [December, revised](trial-fresh/replay.mp4) | 5 / 5 | 33.4 s | 299 / 299 |

On the separately seeded shuffle the previous player found **1 of five** and the revision found **5 of five**. Its fifth match cleared at **33.4 seconds**. I selected the revision for the Mac contest notebook. Across the four one-minute games the organizer received 1,196 of 1,196 scheduled replies. The revision reproduced 1,196 of 1,196 recorded controls on four previously completed decks. The short public circuit matched 596 of 596 original controls. [Per-game comparisons](results.json) · [Archive replays](archives.json) · [Notebook selection](selection.json) · [Read the code change](reader.patch)

The installed source rebuilt the identical notebook and passed 491 tests. [Download the selected notebook](https://github.com/lucronn/sdcp/releases/download/card-between-decisions/sdcp-contest.ipynb) · [Installed test run](installed-suite.txt)

## What the game showed

On the November control's own original pictures the revision reproduced the first 111 moves. At 22.4 seconds it selected another face-down card. In the live pair, the first different control was at 22.4 seconds. 101 of the 112 current pictures through that move were byte-identical between the two independent live games. [Replay of each frozen notebook on each original input stream](live-replays.json)

At 20.75 and 20.80 seconds on the November board, the organizer delivered the same JPEG twice. The second timestamp showed that the two matching faces had stayed still. On the December board the two JPEGs differed, and the same face comparison passed for both squares. [November picture timestamps and coordinates](trial-known/witnesses.json) · [December picture timestamps and coordinates](trial-fresh/witnesses.json)

The player received the written rules, current picture, recent pictures and input receipts. The practice scorer checked that matching faces appeared together and then both squares cleared. The gateway supplied no raw score and wrote a zero to each Parquet file. These are one-minute anonymous practice games on the Mac. [Public fixture and artwork](../deck-choice/README.md) · [The previous failed shuffle](../color-borders/)

## Reproduce the result

From this directory, use Python 3.12 or newer with NumPy, Pillow, Polars, FFmpeg and ffprobe. The first command rebuilds both public source archives. The other two read the original game records and compare the movies with their original pictures. Each capture stores only JPEGs missing from its pinned base.

```sh
python verify_source.py . ../../..
python verify.py . ../../..
python comparison.py . ../../..
```

To repeat the archived decision comparison with the official organizer SDK, use `replay_cards.py --help`. It expects four extracted historical decks, the original November recording, the organizer SDK, both built contestant module directories and the public packet-replay script. [Historical archive names and hashes](../color-borders/archives.json) · [Original November packets](../color-borders/live/fresh-card-inputs.tar.gz) · [Public packet-replay script](../../animated-number-merge/benchmark.py)

[Portable practice source](practice-source.tar.gz) · [Notebook and source identifiers](identity.json)
