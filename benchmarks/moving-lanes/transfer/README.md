# Crossing traffic in a different Frogger game

The latest trial watches for a repeat in each traffic lane. When the same line of cars reappears, earlier pictures can show which vehicle will enter from the edge next. The player measures how long its frog takes to change lanes, then checks the gaps it needs for a route to the pavement. [Frozen notebook and review criteria](https://github.com/lucronn/sdcp/issues/143#issuecomment-7965383506)

| Course | Middle pavement | Furthest confirmed position | Decisions |
| --- | ---: | --- | ---: |
| December, development | 28.75 s | First river platform | 148/149 |
| March, frozen first attempt | 12.35 s | One frog home at 26.80 s | 149/149 |

The opening pictures already showed different traffic on all four road lanes. On the fresh course the frog reached the third river lane at 15.15 seconds, retreated two lanes, then crossed again. It entered the bridge opening at **26.75 seconds**. At **26.80 seconds** it was still there and a new frog appeared on the starting bank. The game asks for five frogs. The earlier notebook reached the first traffic lane from the identical March opening. The frozen participant passed all 627 source tests after its six native helpers were installed. [Full crossing](fresh-bridge-arrival.mp4#t=0.1) · [Jump to the bridge](fresh-bridge-arrival.mp4#t=16.8) · [Both frogs in the original picture](one-frog-home.jpg) · [December replay](from-road-to-river.mp4#t=0.2) · [Participant](moving_lanes.py) · [Lane tests](test_moving_lanes.py)

My first reading stopped at the third river lane. The scorer lost six pictures of the frog mid-turn, then rejected the final picture because it showed two frogs. I reviewed the unmodified March recording after play. Rotating the opening silhouette fills the six missing positions. The same frog stays within 26 pixels of its previous position on **all 329 consecutive frames** from its final departure to its arrival. The review also requires a separate frog on the starting bank and a second frame in the bridge opening. Both earlier comparisons reproduce without a bridge arrival. [Original six scorecards and traffic measurements](road-and-river.json) · [329-frame path with original JPEG identities](fresh-bridge-path.json) · [Independent bridge review](bridge_review.py) · [Control results](bridge-controls.json)

The December player missed the decision at 0.40 seconds, while on the starting bank. Every frame of its later road crossing was delivered. Three intermediate turns of the frog gave the first outline matcher no position. The released player's own 0.45-second picture shows the same pose while turning on the bank. The second reading also matches that outline and its mirror. It still requires a unique frog and an unbroken path through consecutive pictures. The turning picture and the notebook were fixed before the March game. [Calibration picture](turning-on-the-bank.jpg) · [Scorer](../transfer_score.py)

The incoming-traffic forecasts also have measurable errors. On the original 30-second parked-frog recording, 76 of 3,555 sampled positions marked safe contained a vehicle 0.8 seconds later. At 2.4 seconds it was 618 of 9,756. These counts cover projected gaps outside the previous camera boundary. Each comparison uses a later, withheld picture. [All three forecast horizons](incoming-traffic.json) · [Comparison code](check_incoming_traffic.py)

Download and extract the [six original trials and five tested notebooks](https://github.com/lucronn/sdcp/releases/download/moving-lanes-evidence/observed-traffic-games.tar.zst). Each trial has its original JPEGs, actions, Parquet and organizer reports. With Python 3.12, NumPy and Pillow, reproduce the results from this directory. [Archive size and checksum](road-and-river-archive.json)

```sh
python check_games.py /path/to/extracted-archive --check road-and-river.json
python bridge_review.py /path/to/extracted-archive/painted-6-mar --check fresh-bridge-path.json
```

## First attempts

The notebook that crossed the first Frogger course made the same 149 moves as the release on this one. Its instructions said “across” and “bridge”, and its crossing routine missed that wording. Its original screen reader also expected a plain, high-contrast playfield. This game draws cars, logs and frogs with textured sprites. [Original game](https://github.com/y2kiah/frogger/tree/1e279d1c58bb0e2d1431913a76090f89820d962e) · [First course and replay](../)

All four first attempts used the same December course, starting picture, controls and 30-second budget. The first revised player learned the frog color and lane spacing from the pictures. The next also measured faster traffic and left time for each hop to land. It reached the fourth traffic lane at **1.75 seconds**, one row short of the middle pavement. Each player answered all 149 turns. [Fourth-lane camera frame](fourth-lane.jpg) · [Measurements for all four games](december.json)

| Notebook | Furthest landing continuously tracked from the start | First visible Game Over |
| --- | --- | --- |
| Released | Starting bank | 17.10 s |
| Frozen winner from the first course | Starting bank | 17.10 s |
| First textured-board reader | First traffic lane | 3.65 s |
| Revised hop timing | Fourth traffic lane | No banner during the recording |

The original referee learns the live frog's outline from the opening picture, allows for rotation and follows its position through consecutive frames. A landing must be within six screen pixels of the row center. A missing or ambiguous frog breaks the chain. Two consecutive pictures with the Game Over lettering end scoring at the first banner frame. An earlier color-only reading credited the baselines with the first road lane. It could count green marks left by a collision. The opening-outline check confirms neither baseline made a continuous landing there. All four early attempts ended with zero confirmed middle-bank and bridge arrivals. [Referee](../transfer_score.py) · [Registered criteria](https://github.com/lucronn/sdcp/issues/143#issuecomment-7965026279)

Download and extract the [four original recordings and tested notebooks](https://github.com/lucronn/sdcp/releases/download/moving-lanes-evidence/independent-crossing-games.tar.zst). The scorecard includes the archive size and SHA-256. To reproduce a run from the game directory, pass its path and the corresponding notebook hash from the scorecard to the referee.

```sh
python ../transfer_score.py /path/to/painted-2-dec a431845de5deb6ae6072a933a58317c96dd21919c536a5e78edf69483a19bfd2
```
