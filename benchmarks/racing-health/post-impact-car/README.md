# Can the racer find its car after a hit?

On road 680443 the selected racer lost sight of the car under orange particles twice. Holding right longer let it recover, but the winning duration differed between lives. On four post-impact pictures a one- or two-pixel change in the horizontal reading reversed its next steering choice. [Seven live steering experiments](../right-turn-clearance)

The candidate uses the last car position and already queued keys to bound a small search. To accept a horizontal center it must find the two current edges of a 16-pixel car on at least three scan lines. It also needs a dark upper edge and colored pixels near the lower edge with clear exterior. When several centers fit, the ordinary reader decides. When the ordinary reader loses the car, the candidate requires surviving dark and colored bands and counts confirmed fill rows. [Reader change](planner.patch) · [Frozen notebooks](builds.json)

## Registered live test

Race both full notebooks for two minutes on the repeated-crash road (680443), the other known crash road (600198), and Z3, S, T and V. All six layout fingerprints must match the previous qualification. Require a higher best-life score and fewer crashes than the selected racer on 680443. Require an equal or higher score and no extra crashes on each other road. Every pair needs a complete 599-decision clock per entrant. Retain every first attempt. One paired repeat is allowed only for an incomplete clock. If the first stage passes, qualify all 30 prior roads, eight unopened roads, the three other stock games, the installed package and both notebook save layouts before selecting the entrant. [Prior 30-road qualification](../camera-road-horizon/qualification.json)

## Six fresh road pairs

On road 680443 the two general notebooks chose exactly the same controls until **44.80 s**. The original reader lost the car. The new one placed it at **(134, 232)** from the visible edges and chose up, right, up, up. The first changed picture appeared at 45.05 s. The racer finished the two-minute game with **678 points and zero crashes**, against **259 with two crashes**. [Watch the 32-second comparison](impact.mp4#t=0.1) · [Six post-impact pictures and measurements](readings.json)

| Road | Selected best life / crashes | New reader best life / crashes |
| --- | ---: | ---: |
| 680443 | 259 / 2 | 678 / 0 |
| 600198 | 441 / 1 | 489 / 1 |
| Z3 | 675 / 0 | 678 / 0 |
| S | 648 / 0 | 658 / 0 |
| T | 662 / 0 | 637 / 0 |
| V | 678 / 0 | 679 / 0 |

All twelve races had 599 controls and 2,396 native pictures. The new reader won five road scores. It lost 25 points on T, where its first changed choice came at 2.40 s after correcting an existing vertical center from 218 to 220. The first-stage check failed on T. The camera-horizon notebook stays selected. [Clocks and photographed scores](primary.json) · [Changed readings on T](events-t.json) · [Changed readings on 680443](events-holdout4.json)

Four additional live experiments isolated the recovery move. Adding a single right tick saved both previously crashing lives. Removing it made both previous finishers crash. [Four results and accepted keys](recovery/README.md)

The source package passed 732 tests with all six native helpers. The trial notebook, reproducible source and ten Linux race archives are [available together](https://github.com/lucronn/sdcp/releases/tag/racing-post-impact-records). [Archive hashes and source jobs](archives.json) · [Candidate package identity](package.json)
