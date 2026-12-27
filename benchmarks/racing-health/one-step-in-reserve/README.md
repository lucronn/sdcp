# Keeping one step in reserve

In the last picture the player could act on, the orange obstacle was still near the top of the road. It covered rows 16–25. The car was near the bottom at row 243. The road was moving **43.42 pixels per tick**. With four ticks already committed, any new move would land on the fifth, by which time the obstacle would be 217 pixels lower.

I checked the orange pixels inside the car’s projected footprint for each move. All five overlapped. A smaller overlap might still cause a crash. [Original camera and complete replay](../late-departures/results/a/) · [Five projections and seven pictures](approach.json)

| First available move | Wait | Left | Right | Up | Down |
| --- | ---: | ---: | ---: | ---: | ---: |
| Orange pixels in the 17 × 17 footprint | 96 | 56 | 80 | 120 | 24 |

I replayed all **2,999** original decisions. The new driver first disagreed at **331.60 seconds**, 3.70 seconds before the crash. It stayed at row 236 when the released driver moved down. Both moves were clear of orange on that tick. The revision reserves one vertical step while the next command can see just one tick of hazards. [Replay](approach.py) · [Policy change](planner.patch) · [Tests](test_vertical_reserve.py)

Both notebooks are frozen for the first ten-minute runs on four roads and the other three public starter games. [Registration](protocol.md) · [Build hashes](package.json) · [Run](https://github.com/lucronn/sdcp/actions/runs/52071707154) · [Issue](https://github.com/lucronn/sdcp/issues/307)
