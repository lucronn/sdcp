# One extra pixel beside a turning car

The released driver on road 669952 planned a right turn that cleared the pictured obstacle at its normal car width. Extending each side by one pixel reached orange on two of the next four actionable ticks. The first contact under that wider measurement coincided with a drop in visible blue fill on the actual camera. Test whether the car needs a wider berth when turning. [Camera and projected footprints](../opening-right-tick/pictured-paths.json) · [Original road comparison](../next-program-clearance#eight-new-roads)

The candidate makes its ordinary plan first. On a sideways move it checks the four future car positions against the current camera, accounting for scrolling and the keys already queued. If the body stays clear but either side would pass within one extra pixel of orange, it replans with one extra horizontal pixel around the car. The pickup radius and vertical clearance stay the same. [Participant change](planner.patch) · [Source package and 742 installed tests](package.json)

## Registered practice comparison

Compare both frozen notebooks on 669952, 680443, 518136 and 467903 on hosted Linux. On 669952 require a later first crash, a higher first-life score, a higher best-life score and fewer crashes. On the other three require at least as many points and no more crashes, individually. Complete the native decision clocks. Retain the original and permit one repeat for a missed clock.

If all four pass, repeat that per-road test of scores and crashes on the other 42 previously played layouts. Open eight new layouts from Python’s Random(669952) sample, requiring distinct openings, at least as many total points, no more total crashes and preservation of all clean finishes. Compare the three other public games, both notebook save layouts and the identical installed package before replacing the selected release. [Source and notebook identities](builds.json) · [Registered courses](courses.py) · [Score checks](compare.py)
