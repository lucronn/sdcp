# Live qualification on Linux

In the Mac comparison, the player that remembers a sideways tap cleared **8 rows** against **6** across boards C and D. I played both notebooks again in the original game on native Ubuntu. The new player cleared **8** across the same two seeds, against **6** for the release. Each game lasted 60 seconds. [What changed inside the player](../README.md) · [Original Linux run](https://github.com/lucronn/sdcp/actions/runs/51634871905)

| Host | Board | Rows, release → revised | Pieces placed, release → revised |
| --- | --- | ---: | ---: |
| Mac | C | 1 → 3 | 13 → 13 |
| Mac | D | 5 → 5 | 15 → 16 |
| Ubuntu | C | 1 → 3 | 13 → 13 |
| Ubuntu | D | 5 → 5 | 15 → 16 |

![The four original Ubuntu score and row counters](linux-counters.png)

These results qualify the revised notebook for ordinary contest practice. An independent scorer reconstructed the placements and full rows from consecutive game pictures. [Registered comparison](registration.md) · [Seeds, row-clear frames and receipt counts](results.json) · [Board C cameras](https://github.com/lucronn/sdcp/releases/download/pictured-pending-shifts/ubuntu-tetris-c.zip) · [Board D cameras](https://github.com/lucronn/sdcp/releases/download/pictured-pending-shifts/ubuntu-tetris-d.zip)

## What changed across the two hosts?

The revised player received a different decoded picture on Mac and Ubuntu on all **598** decision turns. The independently measured occupied squares matched on all 598, and so did the player's moves. The old player also matched all 598 moves across hosts. Most differences inside the court were small. At 6.20 seconds on board C, 25,432 of 180,000 court pixels differed in at least one RGB channel. Only 15 differed by more than eight levels. All 200 squares agreed on whether they were occupied. [Picture hashes, measurements and all four game pairs](cross-host.json) · [Compare the decoded pictures](cross_host.py)

## Standard contest games

Both versions played Off Line, Blarglike, Cavebots and Asteroid Capitalist in the organizer, 30 seconds per game. On Mac, 596 of 596 moves and 596 of 596 decision pictures matched. On Ubuntu, 596 moves and 596 pictures matched. The comparison checks every frame-numbered request, input receipt, camera digest, pictured practice outcome and saved Parquet row within its host. [Mac original receipts](https://github.com/lucronn/sdcp/releases/download/pictured-pending-shifts/mac-stock.zip) · [Ubuntu original receipts and both saves](https://github.com/lucronn/sdcp/releases/download/pictured-pending-shifts/ubuntu-stock.zip)

On Ubuntu, both organizer save layouts executed all 26 notebook cells, compiled all six native helpers and produced the expected placeholder Parquet. The source archive rebuilt the tested notebook and passed 814 tests. [Package identity](package.json) · [Source suite output](installed-tests.txt) · [Notebook and rebuildable source](https://github.com/lucronn/sdcp/releases/tag/pictured-pending-shifts)

## Installed practice entry

I played board C again through the ordinary workspace link after selecting this release. All **299 moves**, all **299 decision pictures** and all **1,196 camera frames** matched the original candidate game. The installed player placed 13 pieces and cleared three rows. The public installer initially hit the anonymous release lookup limit. It now uses the available GitHub CLI for release metadata and falls back to public HTTP. A separate empty workspace downloaded the selected file and passed its digest check. [Game comparison](entry.json) · [Installation receipts](registry.json) · [Original camera and gateway receipt](https://github.com/lucronn/sdcp/releases/download/pictured-pending-shifts/mac-selected-c.zip) · [Download checksum](entry-archive.json)

## Reproduce the measurements

Run `python verify_results.py NEW_DIRECTORY --download --check` to download the four release archives by checksum and recount the original files. Then run `python cross_host.py NEW_DIRECTORY --check` to compare Mac and Ubuntu camera bytes, decoded pictures, occupied squares and decisions. To repeat a live Ubuntu Tetris pair, run `python live_linux.py c NEW_DIRECTORY` or use board `d`. The stock runner accepts the two public release manifests; on Mac pass `--no-save-layouts`. [Live Linux runner](live_linux.py) · [Stock runner](../../../../../moving-lanes/transfer/color-reads/learned-bounds/road-margins/hosted_stock.py) · [Rebuild the source package](package.py)
