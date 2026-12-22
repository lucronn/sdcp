# Faster decisions on the winning game

I put the five-bay steering and the faster color comparison in one notebook. On the 448 inputs from the May win, full decision CPU fell from **7.47 to 4.37 seconds**, a **41.4%** reduction. Both notebooks reproduced every original move. The timing is the median of five alternating pairs on an Apple M4. [All ten runs](combined-may.json) · [Winning game](../five-frogs-home.mp4)

On the two July recordings, both versions of the steering returned identical decisions on 446 and 448 turns. They also matched the original player’s controls in each game. The combined notebook reproduced all 2,093 prior Minesweeper controls and passed 644 installed tests. [First July camera](combined-old-july.json) · [Second July camera](combined-new-july.json) · [Seven Minesweeper recordings](combined-seven.json)

Apply `reader.patch` to the [river-edge source](../../river-edges/) and build with `python build_submission.py combined.ipynb`. The patch and the full source produced the same notebook, `72eac4105f32ad1e373b006dbab2b52117107f7f7a135a541f4350402c7dbcaa`. The native comparison uses the two original Ubuntu viewports, the four short stock games and both save layouts. [Source patch](reader.patch) · [Frozen notebook digests](builds.json) · [Registered native conditions](https://github.com/lucronn/sdcp/issues/143#issuecomment-7966901747)

The native qualification started after the public river-edge release had been downloaded and verified. The exact combined notebook also has a registered live May game. [Native Ubuntu comparison](https://github.com/lucronn/sdcp/actions/runs/51164970400) · [Live May registration](https://github.com/lucronn/sdcp/issues/143#issuecomment-7966946932)

The combined build also won its **first live May game at 86.4 seconds**. It answered all 449 turns. The camera follows its fifth frog through eleven rows in 397 consecutive pictures. The earlier steering game won at 75.0 seconds and missed one turn. They first chose different moves at 12.8 seconds. [Winning frame](fifth-home.jpg) · [Live scorecard](first-live-may.json) · [Original combined notebook and game](https://github.com/lucronn/sdcp/releases/download/moving-lanes-evidence/combined-steering-may.tar.zst) · [Archive checksum](may-archive.json)

Run `python live_may.py /path/to/extracted-originals --check first-live-may.json` to verify the notebook, the original moves and the final landing.
