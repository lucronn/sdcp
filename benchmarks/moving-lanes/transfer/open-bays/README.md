# Five frogs home

The earlier player got three frogs home on May and then spent 126 decisions on the final platform. Its two open bays were to the left. The revision prefers a safe path that closes the distance when all open bays lie on the same side. It still checks the pictured platform and its movement before each hop. [12-second side-by-side](five-frogs-home.mp4) · [Winning picture](five-home.jpg) · [Steering change and tests](reader.patch)

| First 90-second May games | Earlier player | Revised steering |
| --- | ---: | ---: |
| Distinct bays filled | 3 of 5 | **5 of 5** |
| Confirmed arrivals, seconds | 12.0, 32.8, 42.4 | 12.0, 37.0, 49.8, 62.0, **75.0** |
| Delivered turns | 449 of 449 | 448 of 449 |
| Input errors | 0 | 0 |

At 75.0 seconds the camera showed **You Win!** with a frog in every bay. The last frog is visible for 241 consecutive frames from the starting bank to the second bay. The earlier scorer verifies an arrival by finding a new frog on the bank. The win screen ends the game, so that scorer credited four. A separate finish check follows the fifth route through all eleven rows and verifies all five occupied bays and the win lettering on consecutive pictures. [Final route and winning frame](final-landing.json) · [Both first attempts](may.json)

The revised player missed the turn at 0.4 seconds. The live games first requested different controls at 12.8 seconds. Replaying the earlier notebook on the winning player’s exact pictures isolates a later steering difference. It would have waited at 52.8 seconds, when the winning player pressed left. [Replay on the winning pictures](earlier-reader-on-winning-pictures.json) · [Conditions registered before play](https://github.com/lucronn/sdcp/issues/143#issuecomment-7966367283)

Both notebooks are in the original game archive. To rebuild the revision, apply `reader.patch` to the [river-edge source](../river-edges/) with `patch -p1`, then run `python build_submission.py trial.ipynb`. The rebuilt notebook matched the frozen digest and passed 643 source tests. [Notebook digests](builds.json) · [Download both May games](https://github.com/lucronn/sdcp/releases/download/moving-lanes-evidence/open-bays-may.tar.zst) · [Archive checksum](may-archive.json)

To recreate the video from those originals, run `python film.py /path/to/edge-1-may /path/to/aim-1-may final-landing.json five-frogs-home.mp4`. The resulting file reproduced the published recording byte for byte on the recording machine.

```sh
python games.py /path/to/extracted-originals --course may --check may.json
```

## Unseen July traffic

The opening traffic differed from May on all four road lanes. Both frozen notebooks filled **one of five bays**, the second bay at **33.6 seconds**. After that frog, each reached the second river lane. They were still there when 90 seconds expired. On 181 decisions in that lane each player waited 174 times, moved left five times and moved down twice. The May win did not repeat on this course. [Final camera](fresh-course-finish.jpg) · [Both July scorecards](july.json) · [Second river lane decisions](july-river.json) · [Opening traffic comparison](july-opening-traffic.json)

The earlier notebook received 446 turns and the revision received 448. They gave the same controls on 441 of the 445 turns both received. Neither recorded an input error. Extract the July archive and run `python games.py /path/to/extracted-originals --course july --check july.json`. [Both original July attempts](https://github.com/lucronn/sdcp/releases/download/moving-lanes-evidence/open-bays-july.tar.zst) · [Archive checksum](july-archive.json)

Why did the second frog wait? On each recording the planner evaluated 175 moves on that lane. Both rows of logs were drifting right on every one. A forward hop from the frog’s position passed the landing check **zero times**. On 173 of those turns the camera reader located the frog on a visible log. Its log never overlapped a log in the next lane by enough to land. The other two turns had an ambiguous supporting span. Choosing which log to board one lane earlier is the next experiment. [Measurements from both games](july-platforms.json) · [Replay check](july_platforms.py)
