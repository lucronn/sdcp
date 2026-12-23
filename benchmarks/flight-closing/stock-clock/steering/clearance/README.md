# Steering when the picture shows less room ahead

The trial reverses the planned movement when two consecutive pictures show the open space in that direction shrinking, and the opposite direction is clearer. The original notebook and the trial each played both new courses for two minutes.

| Course | Player | First ship loss | Total game cash | Best single game | Ships left | Restarts |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| C | Released | 26.4 s | $2,180 | $1,460 | 6 | 1 |
| C | Clearance | 25.0 s | $2,230 | $2,090 | 8 | 1 |
| D | Released | 33.6 s | $2,290 | $2,290 | 4 | 0 |
| D | Clearance | 34.6 s | $2,070 | $2,070 | 3 | 0 |

On course C the first different movement occurred at **24.2 seconds**. The two cameras matched through that decision (121 pictures). In the original direction the nearest visible mark went from 40.0 to 19.6 pixels. The other direction offered 40.0 pixels. Distances are capped at 40 on the 200-pixel steering picture.

On course D the first different movement occurred at **27.0 seconds**. The two cameras matched through that decision (135 pictures). In the original direction the nearest visible mark went from 40.0 to 2.9 pixels. The other direction offered 21.2 pixels. Distances are capped at 40 on the 200-pixel steering picture.

On both new **released-player** recordings the trial would have reversed on 32 turns. 4 of those turns preceded a photographed loss by up to 0.4 seconds, compared with 18 of 938 eligible turns overall. It signaled before 4 of 12 confirmed losses. This measures what the cue detected on the same pictures. The table shows what happened in the separately played games.

On course C the organizer applied the changed control after **50 ms**. The first different original picture was drawn **250 ms** after the changed decision and delivered at **400 ms**. The first of two pictures with measured centers at least two pixels apart was drawn at **250 ms**. Each thirty-second repeat matched all 149 controls and decision pictures from its full game. [Receipt frames, image digests and measured centers](response-windows.json)

On course D the organizer applied the changed control after **50 ms**. The first different original picture was drawn **250 ms** after the changed decision and delivered at **400 ms**. The first of two pictures with measured centers at least two pixels apart was drawn at **250 ms**. Each thirty-second repeat matched all 149 controls and decision pictures from its full game. [Receipt frames, image digests and measured centers](response-windows.json)

On the Mac, the median calling-thread time from JPEG to a flight choice went from **0.929 to 0.962 ms**. Each notebook made 3,594 timed choices on the same 599 earlier course pictures. [Timing samples and scope](timing-mac.json)

The participant suite passed 697 tests with the organizer SDK on its import path. Four additional clearance tests passed. The initial suite invocation omitted the SDK and produced 22 import errors. All four first game attempts completed without a refused or missed decision. The organizer supplied no raw score. Each dollar amount comes from the pictured balance.

Rebuild both notebooks and reproduce the exact cameras, control receipts, calibration replays and four scorecards with `python restore_clearance.py CACHE_DIRECTORY`. Use Python 3.12 or later, Pillow 13.0.0, Polars 2.2.0, patch and tar with zstd support. [Registration](registration.md) · [Navigation change](agent.py.patch) · [Scorecards and per-turn distances](results.json) · [Camera download](downloads.json)

## Steering when the lane closes on two new flights

The two new courses paid **$4,470** for the released player and **$4,300** for the clearance trial. On the original paths the cue signaled within 0.4 seconds before **4 of 12** confirmed losses. The released player stays selected. [All four first games, full clocks and game cash](https://github.com/lucronn/sdcp/blob/main/benchmarks/flight-closing/stock-clock/steering/clearance/README.md) · [Original cameras](https://github.com/lucronn/sdcp/releases/download/flight-visible-position-trials/live-clearance-cameras.tar.zst) Both changes moved the pictured ship after 250 ms. The packet showing that movement reached the player after 400 ms. [Watch the game cameras](live-clearance.mp4#t=0.1)
