# Two flowers before the exit

In August, the old endgame rule turned away from two flowers worth 36 points to climb stairs worth 26. Both flowers were visible straight ahead. This candidate reads the current board again before each move. It keeps moving toward a visible pair when it can afford the walk and the pair is worth more than the stairs.

Replayed on the original August camera, the candidate reproduced all 599 moves of the released player, including the turn toward the flowers with 3.6 seconds left. It also matched every recorded move in February and March. In January it matched the first 2,976 moves, then kept the earlier trial's turn toward the stairs with 4.6 seconds left. The rebuilt candidate passed 705 tests. [Four decision traces](replayed.json) · [Player change](pair.patch) · [Frozen notebooks and source identifiers](identity.json)

## Registered independent practice game

The two-minute October 19, 2027 board will run once per player on the same native Ubuntu host, first the selected release, then the candidate. A gain requires the same opening layout, identical decisions and pictures before the final five seconds, all 599 replies accepted for both players, agreement between the live and replayed score readers, and a higher score confirmed on two consecutive game pictures. Keep both practice records even if a clock ends early. Report the organizer's raw and saved scores separately. [Game runner](run.py) · [Comparison](check.py)

## Portable contestant source

The source archive rebuilds the registered notebook, byte for byte. Installing the archive and compiling the native helpers on Mac passed all 705 tests. The stock check exercises the flat and nested competition input layouts and runs both notebooks on a separate July four-game practice circuit. [Source archive identifier](packaged-source.json) · [Packager](package.py) · [Stock check](qualify.py)

## October result

On the two-minute October practice board the original player reached 266 pictured points and the revised player reached 285. They delivered 580 and 588 decisions. 578 controls matched. The first different move came at 115.4 seconds. At 116 game seconds, the last shared camera confirmed 266 and 285. The wall limits stopped play at 116.2 and 117.65 seconds. The registered two-minute scoring comparison remains incomplete. The organizer saved 0.0 and 0.0, respectively. [Original scores, pictures and player downloads](https://github.com/lucronn/sdcp/blob/main/benchmarks/maze-control-clock/last-stairs/two-flowers/october.json) · [Ubuntu run](https://github.com/lucronn/sdcp/actions/runs/51238618462)

The original Ubuntu games and artifact upload completed. The first scoring script failed on a missing before-movement layout receipt. The corrected reader preserves that missing receipt, checks the first settled wall pattern and printed date from the first-floor cameras, and verifies the last two shared score readings. Both originals remain available.

The independent verifier downloads the measured October camera archive, rebuilds the two frozen players, checks the printed date and walls, and compares each score through the last shared frame. From this directory run python restore.py with an empty cache directory. [Original-camera verifier](restore.py)

## When the exception fired

On October's 588 recorded turns, the revised player checked the two-flower exception 1 time and kept its original move for a pair 0 times. On the January winner's actual camera it reproduced all 2,999 moves, including the turn toward the stairs. On the August winner's camera it reproduced all 599 moves, including the turn toward the two flowers. [Decision traces and the final January images](https://github.com/lucronn/sdcp/blob/main/benchmarks/maze-control-clock/last-stairs/two-flowers/opportunities.json)
