# SDCP in motion

## Inside SDCP

[Watch the narrated replay with captions and chapters](../../../../media/practice-demos/command-vision/inside-sdcp.mp4)

I replayed the recorded camera frames through the same offline player. The dots, outlines and key display show the measurements and commands I recovered. The clock under the close-ups shows game time.

| Start | What to watch | Evidence |
| --- | --- | --- |
| 0:00 | Find the red lantern in the upper right. At 0.80 s the player detects five patches of red. One belongs to the lighthouse. | [Detected regions on frame 16](track.json) |
| 0:24 | Three moving targets measure 52 pixels across. The player checks the largest target first and breaks this tie by the rightmost predicted position. | [Three forecasts and selected target](track.json) |
| 0:36 | Four pictures span 150 ms. The center moves about 11 pixels right and four down. Projecting that motion another 200 ms gives (540, 134). Both green paths clear the click. | [Motion fits and click](track.json) |
| 1:00 | The crosshair stays fixed. At 1.10 s the score changes from zero to one. The replay runs 20 times slower and holds on the point. | [Scoring events](../rematch/results.json) |
| 1:12 | Both versions use SDCP. Revision 18 waits at the start prompt. Revision 19 presses Space and starts running. | [Rematch](../rematch/results.json) |
| 1:24 | On the 384 × 240 image, a 69-pixel gap closes at 116.62 pixels per second. That leaves 0.592 s to contact. The player budgets 0.35 s for ascent, then accounts for four queued frames and waits one more. | [Frame 32](runner.json) |
| 1:36 | Space goes down on frame 37 and up on frame 39. The game awards a point on frame 54. This section runs six times slower with extra pauses on the key and point. | [Key timing and result](runner.json) |
| 1:48 | The separate GPT-6.2 Sol comparison uses the same 12 road images in both conditions. The grid visualizes the positions sent as text. Both replies on scene nine say to coast. | [Inputs, actions and timings](../../../../site/road-test/turns.json) |
| 2:12 | The two local players score 9 and 31 out of 48 on rematches and 23 each on new games. | [Local scorecard](../summary.json) |

## Short cut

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
python -I -B runner.py "$out/current/modules" "$out/rematch" "$KIT" "$out/runner.json"
cmp runner.json "$out/runner.json"
```

The replay verifies the notebook modules, camera requests, input receipts and 50 decisions from the first ten seconds. It records accepted motion fits as the player computes them. The 24 selected forecasts match the 24 clicks after launch. A fit has a center and diameter in pixels, a velocity in pixels per frame, and a proposed click location. The green outlines identify regions to avoid.

The runner replay verifies all 17 decisions from the first 3.4 seconds. It records the measured boxes, speed estimate, action queue and first point. The narration uses a synthesized voice.
