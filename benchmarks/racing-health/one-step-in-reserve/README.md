# Keeping one step in reserve

In the last picture the player could act on, the orange obstacle was still near the top of the road. It covered rows 16–25. The car was near the bottom at row 243. The road was moving **43.42 pixels per tick**. With four ticks already committed, any new move would land on the fifth, by which time the obstacle would be 217 pixels lower.

I checked the orange pixels inside the car’s projected footprint for each move. All five overlapped. A smaller overlap might still cause a crash. [Original camera and complete replay](../late-departures/results/a/) · [Five projections and seven pictures](approach.json)

| First available move | Wait | Left | Right | Up | Down |
| --- | ---: | ---: | ---: | ---: | ---: |
| Orange pixels in the 17 × 17 footprint | 96 | 56 | 80 | 120 | 24 |

I replayed all **2,999** original decisions. The new driver first disagreed at **331.60 seconds**, 3.70 seconds before the crash. The planner estimated the car at row 236. The trial chose to wait while the released driver moved down. Both moves were clear of orange on that tick. The revision reserves one vertical step when the current picture shows obstacles for just the first tick of the next command. [Replay](approach.py) · [Policy change](planner.patch) · [Tests](test_vertical_reserve.py)

## What happened on the road

The trial crashed at **335.40 seconds**, two frames after the release. Both drivers crashed once. I kept the released notebook. The trial needed to finish that course without a crash. [Registered criteria](protocol.md) · [Decision](results/qualification.json) · [Issue 307](https://github.com/lucronn/sdcp/issues/307)

| Off Line practice road | Release points | Trial points | Frames on green, release → trial | Crashes, release → trial |
| --- | ---: | ---: | ---: | ---: |
| [Crash course · 1758902611](results/crash/) | 1,908 | 1,908 | 11,230 → 11,232 | 1 → 1 |
| [Standard course](results/stock/) | 3,530 | 3,530 | 11,745 → 11,745 | 0 → 0 |
| [Fresh A · 1384960287](results/a/) | 3,443 | 3,448 | 11,423 → 11,440 | 0 → 0 |
| [Fresh B · 3097146651](results/b/) | 3,536 | 3,536 | 11,773 → 11,773 | 0 → 0 |

The table uses the live practice scorer. The two drivers sent different commands at 331.60 seconds. The first visible change came at 331.85 seconds. The release moved down six pixels while the trial held its position. [Commands and timing](results/crash/stripe-difference.json) · [Original pictures](https://github.com/lucronn/sdcp/releases/download/reserve-racing-step/crash-off_line.tar.gz) · [Archive checksum](results/crash/off_line-archive.json)

![The release moves down. At 335.35 seconds the trial shows 1,909 points, then both scores are visible on the start screens.](turn-photos.png)

## The missing point

The practice scorer reads the picture at each decision, once every four frames. Both cars showed **1,908** on frame 6,704. The trial reached **1,909** on frame 6,707. At the next decision the game had already returned to the start screen. Its score also reads 1,909. The digit reader rejected the first character on both result cards. Its closest match for the printed 1 was a 7, with 71 pixels different against a limit of 65. [Ten frames and digit measurements](turn-photos.json) · [Rebuild the figure](turn_photos.py)

The first check caught the mismatch. I replayed the scorer on the decision frames and checked every supplied picture separately. The trial kept both readings and failed the agreement check. [Live record](results/crash/trial-off_line.json) · [All pictures](results/crash/trial-off_line.audit.json) · [Comparison code](verify.py)

## Where the five points came from

On fresh A the trial spent **0.85 seconds** longer on green. The first steering difference came at 330.80 seconds. The first gap in scoring came nearly three minutes later, at 505.70 seconds. The three gaps lasted seven, three and seven frames. [Frame counts](results/a/stripe-difference.json)

I replayed all 2,999 released controls on that recording. Before each gap the tracker put the car at least 11 pixels right of the stripe center while the stripe was still green. The release steered left each time. The [earlier stripe check](../late-departures/) flags all three decisions, but it would have changed another command at 419.80 seconds. Its score on this road still needs a live test. [Steering and pictures](late-turns.json) · [Replay code](late_turns.py)

## Run checks

Both notebooks played ten minutes on each road. All 23,992 decisions replayed exactly and I checked 95,968 supplied pictures. The other three games matched on all 447 decisions, their pictures and scores. Both scored 15 in Blarglike, 29 in Cavebots and 540 in Asteroid Capitalist. [Starter results](results/starters/) · [Build hashes and 1,016 tests](package.json) · [Native runs](https://github.com/lucronn/sdcp/actions/runs/52071707154) · [All seven pairs and trial notebook](https://github.com/lucronn/sdcp/releases/tag/reserve-racing-step)
