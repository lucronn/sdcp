# Four lanes on a different Frogger game

The notebook that crossed the first Frogger course made the same 149 moves as the release on this one. Its instructions said “across” and “bridge”, and its crossing routine missed that wording. Its original screen reader also expected a plain, high-contrast playfield. This game draws cars, logs and frogs with textured sprites. [Original game](https://github.com/y2kiah/frogger/tree/1e279d1c58bb0e2d1431913a76090f89820d962e) · [First course and replay](../)

All four first attempts used the same December course, starting picture, controls and 30-second budget. The first revised player learned the frog color and lane spacing from the pictures. The next also measured faster traffic and left time for each hop to land. It reached the fourth traffic lane at **1.75 seconds**, one row short of the middle pavement. Each player answered all 149 turns. [Fourth-lane camera frame](fourth-lane.jpg) · [Measurements for all four games](december.json)

| Notebook | Furthest landing continuously tracked from the start | First visible Game Over |
| --- | --- | --- |
| Released | Starting bank | 17.10 s |
| Frozen winner from the first course | Starting bank | 17.10 s |
| First textured-board reader | First traffic lane | 3.65 s |
| Revised hop timing | Fourth traffic lane | No banner during the recording |

The referee learns the live frog's outline from the opening picture, allows for rotation and follows its position through consecutive frames. A landing must be within six screen pixels of the row center. A missing or ambiguous frog breaks the chain. Two consecutive pictures with the Game Over lettering end scoring at the first banner frame. An earlier color-only reading credited the baselines with the first road lane. It could count green marks left by a collision. The stricter check confirms neither baseline made a continuous landing there. All four attempts ended with zero confirmed middle-bank and bridge arrivals, so the registered test on a second seed remains pending. [Referee](../transfer_score.py) · [Registered criteria](https://github.com/lucronn/sdcp/issues/143#issuecomment-7965026279)

Download and extract the [four original recordings and tested notebooks](https://github.com/lucronn/sdcp/releases/download/moving-lanes-evidence/independent-crossing-games.tar.zst). The scorecard includes the archive size and SHA-256. To reproduce a run from the game directory, pass its path and the corresponding notebook hash from the scorecard to the referee.

```sh
python ../transfer_score.py /path/to/painted-2-dec a431845de5deb6ae6072a933a58317c96dd21919c536a5e78edf69483a19bfd2
```
