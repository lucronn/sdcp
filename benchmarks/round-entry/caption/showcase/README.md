# SDCP in motion

[Watch the 52-second film](../../../../media/practice-demos/command-vision/sdcp-in-motion.mp4)

| Time | What’s on screen | Evidence |
| --- | --- | --- |
| 0–4 s | The last four seconds of the Lantern Bay rematch. The game displays 72 catches in 30 seconds. The practice judge caps the score at eight. | [Final picture](../rematch/aim-596.jpg) |
| 4–16 s | GPT-6.2 Sol received the same 12 road pictures as either screenshots or measurements computed locally. The film draws the numbers on a grid. The model received text. The 1.5 s count includes preparing the input, the model call and checking its answer. | [Inputs and times](../../../../site/road-test/turns.json) · [Inspect turn nine](https://lucronn.github.io/sdcp/road-test/#turn-9) |
| 16–28 s | The offline players in revisions 18 and 19 both use SDCP. The runner plays at double speed. The dotted line connects the two requested drag coordinates. | [Rematch actions](../rematch/results.json) |
| 28–36 s | The player measured four positions of the red lantern at 50 ms intervals and aimed four frames ahead. The close-up shows the recorded click at (540, 134) and the point that appeared at 1.10 seconds. | [Recorded positions and decisions](track.json) |
| 36–48 s | Final scores on familiar and new games. The two players tied on all six new games. | [Scores and replay checks](../summary.json) |

The matched road test measures response time. Observation size counts just the image or text sent on each turn. In the two original live race pairs each method won once.

## Reproduce the tracking marks

After the [parent replay](../README.md#rebuild-and-replay), point `out` at its output directory. From this folder run the following commands with the same offline kit.

```sh
python -I -B track.py "$out/current/modules" "$out/rematch" "$KIT" "$out/motion.json"
cmp track.json "$out/motion.json"
```

The replay verifies the notebook modules, camera requests, input receipts and 50 decisions from the first ten seconds. It records accepted motion fits as the player computes them. The 24 selected forecasts match the 24 clicks after launch. A fit has a center and diameter in pixels, a velocity in pixels per frame, and a proposed click location. The green outlines identify regions to avoid.
