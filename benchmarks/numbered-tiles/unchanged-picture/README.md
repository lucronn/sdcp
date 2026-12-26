# Reuse the last numbered-puzzle picture

The earlier notebook kept decoding the same camera JPEG while a solved puzzle sat on screen. The revised notebook compares the complete encoded bytes and requested width. When both match it reuses one decoded thumbnail. It still reads the board and considers the current input receipt on every turn. The first observation of another episode starts a fresh reader. [Watch the measured decode counts](../../../media/practice-demos/numbered-picture-reuse/puzzle-decodes.mp4) · [Participant change](reader.patch) · [Same-picture clock, receipt and resize tests](test_repeated_puzzle_picture.py) · [Real opening-boundary check](boundary.json)

## Decision time

Each notebook played back the 449 wire-verified decisions from the same original 90-second episode on each host. Each timed sample ran in a fresh participant process. The table gives median decision-thread CPU milliseconds across six alternating samples per notebook. The solution boundary comes from the independently scored game pictures. The organizer’s capture and interval clocks are unchanged. [Prior camera and outcomes](../../submission-output/runner-and-fifteen/) · [Timing method](timing.py) · [Registered thresholds](registration.md)

| Host | JPEG decodes | Through solution, ms | After solution, ms | Total, ms | Total CPU saved |
| --- | ---: | ---: | ---: | ---: | ---: |
| [Mac](mac-timing.json) | 449 → 94 | 210.1 → 197.5 | 289.0 → 32.3 | 499.1 → 229.7 | 54.0% |
| [Ubuntu](ubuntu-timing.json) | 449 → 112 | 578.8 → 467.6 | 1122.6 → 78.9 | 1695.5 → 546.4 | 67.8% |

The player used 6.0% less decision CPU on the Apple M4 and 19.2% less on Ubuntu through the first solved picture. After that point the camera kept delivering the stationary board, where reusing a thumbnail saved 88.8% and 93.0% respectively.

## Fresh games

Each pair used one previously unplayed shuffle, the same unmodified organizer and the same written keyboard instructions. The board reader scored each legal swap from original camera pictures and the accepted input. Each game ran for 60 seconds. The two columns show previous / revised. [Mac scorecards](mac-games.json) · [Ubuntu scorecards](ubuntu-games.json) · [Original recordings and source archives](https://github.com/lucronn/sdcp/releases/tag/numbered-picture-reuse)

| Host | Board | Slides | Solved | Matching controls | Matching decision pictures |
| --- | --- | ---: | ---: | ---: | ---: |
| Mac | 814651 · tile arrows | 73 / 73 | 30.0 / 30.0 s | 299/299 | 299/299 |
| Mac | 239764 · gap arrows | 58 / 58 | 23.6 / 23.6 s | 299/299 | 299/299 |
| Ubuntu | 814651 · tile arrows | 73 / 73 | 29.8 / 29.8 s | 299/299 | 299/299 |
| Ubuntu | 239764 · gap arrows | 58 / 58 | 23.4 / 23.4 s | 299/299 | 299/299 |

Kaggle completed a private version 1 save, returned all 27 source cells and built seven matching Linux helpers. The downloaded notebook reproduced all 898 original decisions across the Dinosaur-to-Fifteen handoff in a single server. Across four live starter openings, 596 of 596 actions and picture hashes matched the prior Kaggle-built notebook. The complete installed suite passed 951 tests. The release is the selected practice download. An empty registry installed it and verified the same bytes on a second check. [Hosted save](kaggle/hosted.json) · [Handoff](handoff.json) · [Starter openings](starters.json) · [Qualification](qualification.json) · [Practice selection](selection.json)

## Reproduce

The organizer's median live reply time over each full game fell on both boards on both hosts. Up to the solution, three pairs had a lower median. On the Mac tile-arrow board it rose from 3.28 to 3.77 ms. These are elapsed times from one live game per notebook and board. The CPU table above uses six paired replay samples per host. [Live reply times by phase](relay.json) · [Recount from the release cameras](relay.py)

### Run the checks

The [Ubuntu workflow](../../../.github/workflows/repeated-puzzle-picture.yml) runs [native.py](native.py) on a fresh x86-64 host. It fetches the pinned parent, original camera and independent game assets, rebuilds both notebook packages, and runs all paired timings and fresh games. Each timing sample includes the complete participant step. Request reconstruction and picture verification happen before the timer starts.

To rerun the timing separately, use the Python environment and directories produced by that workflow. The previous and revised participant folders must include their seven native helpers. The JSON contains every CPU and elapsed-time sample, phase boundary, matched request digest and decode count.

```sh
python timing.py measure ubuntu WORK/selected/installed WORK/candidate/installed WORK/selected/kit WORK/original/games/board timing.json
```

Run `python qualify.py` to recompute the thresholds from the checked-in timing samples, game scorecards and Kaggle receipts. The [release manifest](archives.json) identifies every download. [GitHub Actions run](https://github.com/lucronn/sdcp/actions/runs/52008959642) · [Issue 289](https://github.com/lucronn/sdcp/issues/289)
