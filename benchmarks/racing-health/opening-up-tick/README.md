# What did 50 milliseconds of up change?

At 5.40 seconds on road 467903 both racers saw the same obstacle and asked to go left. The wide-clearance racer also asked for one tick of up. In the original two-minute races both finished cleanly, on 642 and 639 points. The early and late steering comparison placed the cost in the first 48 seconds. [Eight earlier races](../clearance-switch#eight-two-minute-races)

## Registered comparison

Reproduce both unmodified drivers. Exchange only the frame-108 reply on its registered picture in two more two-minute Linux runs. Each driver chooses every following command from its own camera. Verify the exact keys accepted by the game, every picture through the first possible effect and all 599 decisions. Keep short attempts and allow one paired repeat for a missed clock. A clean score of at least 642 from the wider driver with the original reply would recover the three lost points. [Picture and accepted keys](choices.json) · [Notebook identities](builds.json)

## Both drivers gained points

Removing the 50 ms press of up took the wide-clearance driver from **639 to 643**. Giving the same press to the released driver took it from **642 to 648**. Each kept driving for the rest of the two minutes, and all four finished without a crash. The wider driver cleared the registered 642-point target. [Watch all four starts and finishes](tick.mp4#t=0.1)

| Driver | Its own reply | Exchanged reply |
| --- | ---: | ---: |
| Released driver | Left only · 642 | Left then up · 648 |
| Wider driver | Left then up · 639 | Left only · 643 |

The unmodified controls reproduced every original command and picture. Both eligible exchanges changed the requested reply at frame 108 and the first picture at frame 114, exactly when the changed key could appear. Both projected paths already touched nine obstacle-edge pixels on the first tick. Going up removed three edge pixels on the second tick. The score effect depended on how each driver steered afterward. [Measured paths](pictured-turn.json) · [Scores, prefixes and program comparisons](results.json)

In the first exchange pair the wider driver missed the second scheduled decision and scored 638. I kept the recording. Both cars completed all 599 decisions and supplied all 2,396 camera frames in the registered paired repeat. The new general rule that compares time to first contact was tested separately on twelve roads. [First-attempt clocks](original-clocks.json) · [Original archives including the repeat](https://github.com/lucronn/sdcp/releases/tag/racing-opening-up-records) · [Twelve-road result](../later-side-contact#twelve-finished-roads)
