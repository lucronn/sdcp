# Checking the start screen during play

The player made a small copy of the screen to check whether Breakout had started on every turn. On three courts, the start check discarded that copy on 142 of 149 turns. The trial requests the copy when the start check reaches the code that reads it. The court reader still looks for the ball and paddle. [Counts on the three original games](eligibility.json) · [Replay the opening checks](eligibility.py)

| Recorded game | Turns delivered | Released notebook, decision CPU | Trial, decision CPU | Reduction |
| --- | ---: | ---: | ---: | ---: |
| Breakout | 149 | 1,066 ms | 917 ms | 14.0% |
| Falling blocks | 148 | 379 ms | 360 ms | 5.0% |

Each time is the median CPU used by the complete participant across one recorded game, over five alternating fresh-process pairs on an Apple M4. Both builds made the same 297 decisions. Both also matched the historical Breakout player on 149 of 149 moves. The two current builds each matched the older falling-block player on 90 of 148 moves. Its recording missed one scheduled turn. [Original Breakout recording](../paddle-walls/command-clock/A-trial/) · [Original falling-block recording](../blocks-trial/) · [All ten timing samples for each game](timing.json)

The registered target was 15% in both games. The selected notebook stays at `191f9907`. [Registered comparison](https://github.com/lucronn/sdcp/issues/142) · [Notebook release](https://github.com/lucronn/sdcp/releases/tag/cached-minefield-tiles)

## Fresh Breakout game

Both players returned nine balls and cleared 14 bricks on a new court. They made the same 149 moves, and every one of the 596 delivered pictures matched, including the last. The game started with three spare-paddle icons and dropped to two at 23.35 seconds. [Picture-by-picture score](fresh.json) · [Original cameras for both players](https://github.com/lucronn/sdcp/releases/download/paddle-command-clock/active-play-breakout-cameras.tar)

To check the fresh pair, verify the bundle's SHA-256 (`ea2480f6590d1b842718ec31462bb7e81dd8895b1f28adeaad1c8a7ec4288a0b`), extract it into an empty directory and run `python fresh.py /path/to/extracted-cameras`. The referee verifies both notebook identities, every delivered JPEG and the input receipts before counting ball returns across five consecutive photographs.

## Reproduce the decision timing

Extract the selected release's `practice-source.tar.gz` to a directory. Make a second copy, apply `reader.patch` with `patch -p1` from that copy, and copy `test_round_start_read.py` to its `tests` directory. Use Python 3.12 with the contest dependencies and local SDK.

```sh
python measure.py /path/to/release /path/to/organizer-kit --candidate /path/to/candidate
```

The command rebuilds both notebooks and checks their identities. It verifies each public archive and JPEG, constructs the original observations, then times the regular participant callback. The old controls and scores are read by the referee. [Participant patch](reader.patch) · [Regression tests](test_round_start_read.py)
