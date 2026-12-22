# Crossing moving traffic and water

The released notebook never showed a hop beyond the starting bank. The candidate crossed three lanes of traffic, the middle bank and three rows of moving platforms. It reached the far bank after **8.85 game seconds**. The original camera shows all nine rows of forward progress. [Watch the 11-second comparison](crossing-the-lanes.mp4#t=0.3) · [Hold on the landing picture](crossing-the-lanes.mp4#t=9)

| First Mac game | Released notebook | Frozen candidate | Turns per player |
| --- | --- | --- | ---: |
| 720 × 640, December 22 | 0 crossings | Far bank at 8.85 s | 149/149 |
| 900 × 720, February 25 | 0 crossings | Far bank at 8.85 s | 149/149 |

The two seeds and written briefs differed. At six lane centers, every visible sample of the moving obstacles matched across all 596 delivered frames. These are two settings on one traffic pattern. Each game drew 600 frames. The green marker went out of view after reaching the far bank. The referee gives credit once for the visible crossing. The released player had 192 unreadable frames on the first game. All its readable positions were on the starting bank. The first development notebook also crossed at 8.85 seconds. [All five scorecards and the traffic comparison](mac-games.json) · [Registered criteria and frozen notebook](https://github.com/lucronn/sdcp/issues/143)

The participant uses the written controls, identifies the small colored player and the stationary banks, and compares obstacle edges in two camera pictures to estimate how far a gap or floating platform moves during a hop. It requests one key at a time and reads the player position again. The game runs unchanged in the public practice organizer. [Upstream game](https://github.com/CodingTrain/Frogger/tree/ec7b2c6995bb89dcf63a84de4bfe09c137807f1a) · [Participant patch](reader.patch) · [Tests](test_moving_lanes.py)

## The same crossing on Ubuntu

On Ubuntu 24.04 the early candidate reached the far bank at **9.25 seconds** in each of the two layouts. The comparison release stayed on the starting bank in both. All four games delivered 149 of 149 turns. Across four other organizer games the players gave the same controls and received the same pictures on all 596 turns. The source suites passed 618 and 624 tests respectively, and the candidate ran through both notebook save layouts. The first hosted attempt stopped during browser setup on Ubuntu 26.04. These results are from its Ubuntu 24.04 rerun. [First attempt](https://github.com/lucronn/sdcp/actions/runs/51151417567) · [Ubuntu 24.04 run](https://github.com/lucronn/sdcp/actions/runs/51155835254) · [Scorecards](native-results.json)

Extract the [original Linux games and save files](https://github.com/lucronn/sdcp/releases/download/moving-lanes-evidence/monochrome-ubuntu-originals.tar.zst) and run `python native.py /path/to/extracted-originals --check native-results.json`. The archive contains 13,369,195 bytes. [Archive checksum](native-archive.json)

## Reproduce the results

A [second, independently written Frogger game](transfer/) tests whether the player can use the same skill on different artwork and traffic.

Download the [five original games and notebooks](https://github.com/lucronn/sdcp/releases/download/moving-lanes-evidence/crossing-original-games.tar.zst). The archive is 9,607,181 bytes, SHA-256 `0d4605d5f9dc221f445be38071d9767542143fb8ad6ac4231d56175d5e527800`. Extract it with Zstandard and tar. From this directory, run the following with Python 3.12, NumPy and Pillow.

```sh
python verify.py /path/to/extracted-originals --check mac-games.json
```

The verifier reads the actual camera JPEGs, input acknowledgments and organizer clock for each game. The scorekeeper tracks the green piece from its starting bank to the top row, dropping the current crossing if an intermediate frame or player position is missing. To rebuild the candidate, extract the [released practice source](https://github.com/lucronn/sdcp/releases/download/cached-minefield-tiles/practice-source.tar.gz), run `patch -p1 < /path/to/reader.patch` there, copy the test into `tests/` and run `python build_submission.py candidate.ipynb`. The resulting notebook matches the [registered SHA-256](builds.json).
