At 7:09.4 of a ten-minute Snake game the body was 126 squares long. There were 94 free squares ahead and 99 above. The previous player kept going straight. It crashed at 7:27.

I want to see whether tracking the order of the body helps. At a fork the player can ask when a square will open, whether the next turn will arrive in time, and whether there is a way out after eating. The camera and action acknowledgments have to support that forecast.

I started the two known control runs from #381 while building this candidate. I froze both notebooks and drew an additional seed before starting the challenger. I'll compare three pairs of ten-minute browser games. Each pair uses the same briefing, browser, seed, date and initial pictures.

- On the known tall board the candidate must finish with zero resets, reach at least 126 squares and collect at least 159 food items.
- On the known wide board and the new draw it must avoid extra resets and collect at least 95% of each control’s pickups.
- I’ll verify all 2,999 decisions per game and check every camera frame, action acknowledgment and game clock. Any delivery error fails the run. A qualified replacement also needs the earlier tests, four starter comparisons and a replay from Kaggle's private offline CPU download.

| Input | Frozen value |
| --- | --- |
| Previous notebook | `6df76b4427c2d61c353c86af0ab027373985820981fa918289edd5e19370ba4d` |
| Candidate | `88acccb1cd01180cdee29193558a34b7343a546993d1e6eea352a5aafff889a2` |
| Courses, recorder, judge and replay | `5ab259ee9e09758114c49b9efed51ac41706f5114383c308b4a15519d47c6e19` |
| Known courses | field_a on 2026-12-19 and field_b on 2026-12-21 with salt gga-v1 |
| Additional course | field_b on 2026-12-21 with salt `tail-e3df2c867f6757e5`, seed 288090397 |

[Previous long games](https://github.com/lucronn/sdcp/tree/main/benchmarks/trail-escape)
