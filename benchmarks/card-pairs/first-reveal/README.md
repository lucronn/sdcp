# The truck it had already seen

The gateway delivered a new picture every 50 milliseconds and asked the notebook to choose a move every 200. On both shuffles the trial clicked its second card at 4.2 seconds. The release clicked at 4.4. The trial ended up taking **two more clicks and 3.4 seconds longer on each board**. I kept the released notebook. [Watch both shuffles](card-turns.mp4) · [Registered experiment](https://github.com/lucronn/sdcp/issues/99)

| One-minute Mac practice game | Board clicks | Directly verified pairs | Return to deck chooser |
| --- | ---: | ---: | ---: |
| [Shuffle A, released](parent-a/gateway.json) | 14 | 4 / 5 | 38.10 s |
| [Shuffle A, trial](trial-a/gateway.json) | 16 | 4 / 5 | 41.50 s |
| [Shuffle B, released](parent-b/gateway.json) | 14 | 5 / 5 | 39.10 s |
| [Shuffle B, trial](trial-b/gateway.json) | 16 | 4 / 5 | 42.50 s |

On shuffle A the release recognized a red dump truck it had seen earlier. The trial’s slightly earlier picture missed its match threshold, so it tried an unseen card. On shuffle B the same thing happened at the eighth choice. Each player received 299 of 299 scheduled turns in each game. The offline replay reproduced all **1,196 controls**. [The three truck pictures](truck.png) · [Card choices and comparison readings](replays.json) · [Per-game results and original picture IDs](results.json)

![The truck seen earlier and the two prints at the moment each player picked the next card](truck.png)

The registered scorer follows two confirmed clicks, sees matching faces together and then sees both squares clear. It verified four or five pairs per game. The original gateway returned a zero and supplied no raw score for this practice fixture. I added the chooser check after seeing the release’s first run. It compares the central three quarters of the image on each axis with the opening chooser, pixel for pixel, on two consecutive camera samples. The chooser time is separate from the registered pair-count decision. [Measurement added after the first game](https://github.com/lucronn/sdcp/issues/99#issuecomment-7928883319)

The release and trial answered the same first 20 turns on both boards. On turn 21 the trial used pictures at 4.15 and 4.20 seconds to make its first different choice. Replaying each notebook on the other’s original packets gave the same first difference. The change ran only after a confirmed first click, on the measured card, with two fresh pictures and the normal texture and stability thresholds. [Source and test changes](reader.patch) · [Frozen notebook identities](frozen.json) · [Clean 505-test rebuild](rebuilt-suite.txt) · [Follow-up experiment](https://github.com/lucronn/sdcp/issues/100)

## Reproduce

From this directory, install NumPy, Pillow and Polars with Python 3.12 or newer and put FFmpeg and ffprobe on the path. The native rebuild needs a C compiler and the libjpeg development headers (`libjpeg-dev` on Debian or Ubuntu). Run `python rebuild.py` to rebuild both exact notebooks and their native helpers, `python audit.py` to score all four original games, `python film.py` to check the comparison against its source frames and `python truck.py` to verify the three card pictures. The full game archives are [release A](parent-a/capture.tar.gz), [trial A](trial-a/capture.tar.gz), [release B](parent-b/capture.tar.gz) and [trial B](trial-b/capture.tar.gz). Each trial archive reuses JPEGs from the release on its own board. The audit reconstructs the complete input streams and checks their hashes.

To repeat the decision replay with the extracted organizer SDK, run `python rebuild.py --sdk /path/to/sdk --output /tmp/card-builds`. Then run, for example, `python trace.py trial-a trial /path/to/sdk /tmp/card-builds/trial`. Use `parent` with the matching build directory to test the release on the same pictures.
