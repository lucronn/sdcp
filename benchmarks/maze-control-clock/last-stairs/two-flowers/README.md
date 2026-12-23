# Two flowers before the exit

In August, the old endgame rule turned away from two flowers worth 36 points to climb stairs worth 26. Both flowers were visible straight ahead. This candidate reads the current board again before each move. It keeps moving toward a visible pair when it can afford the walk and the pair is worth more than the stairs.

Replayed on the original August camera, the candidate reproduced all 599 moves of the released player, including the turn toward the flowers with 3.6 seconds left. It also matched every recorded move in February and March. In January it matched the first 2,976 moves, then kept the earlier trial's turn toward the stairs with 4.6 seconds left. The rebuilt candidate passed 705 tests. [Four decision traces](replayed.json) · [Player change](pair.patch) · [Frozen notebooks and source identifiers](identity.json)

## Registered independent practice game

The two-minute October 19, 2027 board will run once per player on the same native Ubuntu host, first the selected release, then the candidate. A gain requires the same opening layout, identical decisions and pictures before the final five seconds, all 599 replies accepted for both players, agreement between the live and replayed score readers, and a higher score confirmed on two consecutive game pictures. Keep both practice records even if a clock ends early. Report the organizer's raw and saved scores separately. [Game runner](run.py) · [Comparison](check.py)

## Portable contestant source

The source archive rebuilds the registered notebook, byte for byte. Installing the archive and compiling the native helpers on Mac passed all 705 tests. The stock check exercises the flat and nested competition input layouts and runs both notebooks on a separate July four-game practice circuit. [Source archive identifier](packaged-source.json) · [Packager](package.py) · [Stock check](qualify.py)

## October result

With 4.6 seconds left, the released player went left and the revised player took the stairs. At the last shared camera the revised player led **285–266**. The wall limit stopped the two runs at 117.65 and 116.2 game seconds, respectively. The registered comparison required 120. [Original scores, pictures and player downloads](https://github.com/lucronn/sdcp/blob/main/benchmarks/maze-control-clock/last-stairs/two-flowers/october.json) · [Ubuntu run](https://github.com/lucronn/sdcp/actions/runs/51238618462)

The original Ubuntu games and artifact upload completed. The first scoring script failed on a missing before-movement layout receipt. The corrected reader preserves that missing receipt, checks the first settled wall pattern and printed date from the first-floor cameras, and verifies the last two shared score readings. Both originals remain available.

The independent verifier downloads the measured October camera archive, rebuilds the two frozen players, checks the printed date and walls, and compares each score through the last shared frame. From this directory run python restore.py with an empty cache directory. [Original-camera verifier](restore.py)

## When the exception fired

October offered no flowers on the proposed route. On the winning January and August recordings, the revised player reproduced all 2,999 and 599 moves respectively. [Decision traces and the final January images](https://github.com/lucronn/sdcp/blob/main/benchmarks/maze-control-clock/last-stairs/two-flowers/opportunities.json)

Each run had six minutes of wall time, including 30 seconds reserved to stop. The release used 21.6 seconds loading and 308.4 playing. The revision used 20.1 and 309.9 seconds. The cameras recorded 580 and 588 decisions. The organizer counted 579 and 587 replies before teardown, with zero refused or dropped. Both organizer score rows saved 0.0. [Original clocks and decision totals](https://github.com/lucronn/sdcp/blob/main/benchmarks/maze-control-clock/last-stairs/two-flowers/opportunities.json)

## Stock compatibility outcome

The revised maze notebook passed its 705 installed tests and both competition input layouts on Ubuntu. All 596 controls and original pictures matched the release across four standard half-minute games. [Frozen notebook](https://github.com/lucronn/sdcp/releases/download/maze-two-visible-flowers-trial/sdcp-contest.ipynb) · [Reproducible source](https://github.com/lucronn/sdcp/releases/download/maze-two-visible-flowers-trial/practice-source.tar.gz) · [Original stock scores and save records](https://github.com/lucronn/sdcp/blob/main/benchmarks/maze-control-clock/last-stairs/two-flowers/stock-qualification.json)
