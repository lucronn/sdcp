# Can a nearby battery pay for a flower?

On December 6 I reached floor 24 with one charge. The closest battery was four steps away. Two floors earlier I had a choice. Walking straight to the exit via one battery took 19 steps. Visiting a second battery first would take 27. It would give back six of the eight extra steps. A flower was four steps from that battery. [Original game](../harvest-step/series-results.json) · [Cost calculation](../return-intercept/station_limit.py)

I built the [trial](candidate.json) from the [selected source](../harvest-step/package.json). I’ll test the first four minutes of the December 6, 2035 practice maze once on each of Mac and Ubuntu. The comparison is the selected notebook’s [original Ubuntu game](../harvest-step/series-archives.json). This board supplied the idea.

- Use the organizer camera and the previous input receipt. At each decision, consider only batteries at most four steps away and within four steps of a flower. Leave immediate pickups and existing chases alone. Start from a stationary exit estimate of four to six and require at least four after the detour. Give the flower zero credit until the counter changes. Check the next picture before committing to another step.
- Check both installed builds against the same package and all 102 organizer files. Keep the first clocks and check each game against its own camera. Require 1,199 decisions and 1,198 following acknowledgments, matching seed and opening, the same first 930 replies and identical pictures through frame 3,724. I expect Up instead of Left at 186.2 seconds.
- Check where the player actually went, every pickup, the charge entering the next rooms and the highest pictured score. To try fresh boards I need both new runs to exceed **1,032** and get beyond floor 24. A missed check or a loss holds the trial.
- Replay the three original December 3–5 cameras on the same build. Require all 3,597 commands to match. Keep the current release selected during the test.

## Same-host check

In the first nine seconds, 44 of 45 JPEG digests differed between the Mac and the original Ubuntu camera. All commands, decoded boards and counters agreed. I’m adding a Mac game with the selected notebook before the trial reaches its first possible change. I’ll keep the original Ubuntu comparison and the full cross-host counts. I’ll also check each pair on the same host for byte-identical pictures through frame 3,724. The score, control and clock thresholds in the [original plan](https://github.com/lucronn/sdcp/blob/dd391a29a07e46f47472ad9b4ddc351fadf614f1/benchmarks/maze-reserves/station-approach/protocol.md) stand. I’ll report the original cross-host picture check separately.
