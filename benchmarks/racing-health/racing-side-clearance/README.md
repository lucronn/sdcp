# One extra pixel beside a turning car

The released driver on road 669952 planned a right turn that cleared the pictured obstacle at its normal car width. Extending each side by one pixel reached orange on two of the next four actionable ticks. The first contact under that wider measurement coincided with a drop in visible blue fill on the actual camera. Test whether the car needs a wider berth when turning. [Camera and projected footprints](../opening-right-tick/pictured-paths.json) · [Original road comparison](../next-program-clearance#eight-new-roads)

The candidate makes its ordinary plan first. On a sideways move it checks the four future car positions against the current camera, accounting for scrolling and the keys already queued. If the body stays clear but either side would pass within one extra pixel of orange, it replans with one extra horizontal pixel around the car. The pickup radius and vertical clearance stay the same. [Participant change](planner.patch) · [Source package and 742 installed tests](package.json)

## Registered practice comparison

Compare both frozen notebooks on 669952, 680443, 518136 and 467903 on hosted Linux. On 669952 require a later first crash, a higher first-life score, a higher best-life score and fewer crashes. On the other three require at least as many points and no more crashes, individually. Complete the native decision clocks. Retain the original and permit one repeat for a missed clock.

If all four pass, repeat that per-road test of scores and crashes on the other 42 previously played layouts. Open eight new layouts from Python’s Random(669952) sample, requiring distinct openings, at least as many total points, no more total crashes and preservation of all clean finishes. Compare the three other public games, both notebook save layouts and the identical installed package before replacing the selected release. [Source and notebook identities](builds.json) · [Registered courses](courses.py) · [Score checks](compare.py)

## Same cameras, before the live result

I replayed the released driver's 26,654 accepted decisions from all 46 courses. On those fixed inputs the revised notebook returned a different command 642 times, across 45 roads. On 669952 its first change was at 4.80 seconds. It asked for two right ticks and an up tick, starting the turn 50 ms earlier. The released driver asked for one right tick. The sets of live races measure the resulting scores. [Fixed-camera comparisons](prior-decisions.json) · [Every different command on the target](target-replay.json)

## Four fresh pairs

The new racer finished road 669952 with **687 points and zero crashes**. The released notebook crashed 21 times and scored 32 on its best life. The new racer replanned 13 times on that course. On 518136 it also turned a crash into a clean finish. Road 467903 fell from 642 to 639, missing the registered per-road score requirement.

| Road | Released points / crashes | Candidate points / crashes |
| --- | ---: | ---: |
| 669952 | 32 / 21 | 687 / 0 |
| 680443 | 675 / 0 | 678 / 0 |
| 518136 | 374 / 1 | 665 / 0 |
| 467903 | 642 / 0 | 639 / 0 |

All four courses completed two minutes in both notebooks. Each returned 599 controls. The camera histories include all 2,396 frames per race. Best-life scores totaled 2,669 against 1,723, and crashes totaled zero against 22. The previous notebook stays selected. The wider runs and save checks were conditional on passing this screen. [Watch the comparison](clearance.mp4#t=0.1) · [Complete course records](primary.json) · [Selection result](qualification.json) · [Original recordings and tested candidate](https://github.com/lucronn/sdcp/releases/tag/racing-side-clearance-records)
