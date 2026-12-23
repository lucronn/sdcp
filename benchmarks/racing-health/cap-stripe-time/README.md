# How much of the scoring stripe is one wider turn worth?

On the first turn that separated two recorded drivers on road 231277, going wide kept the car on the green scoring stripe for just one of the next four ticks. Ordinary steering kept it there for all four. On road 669952, going wide gave up two ticks. On 140916, it gave up none. The driver can measure this difference from the road image and the arrow keys already in flight. [Prior races](../confirm-the-crash/) · [Participant change](planner.patch)

Replaying the frozen candidate through each original camera history reproduced every prior reply up to the first changed turn. It rejected the three-tick expense on 231277 and kept the two other turns. [All three pictures, directions and choices](prior-choices.json)

## Registered before the races

Compare the selected notebook to one that accepts the wider turn after a crash only if it gives up at most half of the coming steering interval. Both use the same checks for visible edge contact, height and turn direction. Give each notebook two minutes on eight familiar roads and 16 new ones. The new numbers are the first sixteen distinct six-digit draws from Python Random seeded with 202612231956, skipping six-digit numbers in the checked-in racing studies at f469bbb9. Alternate which notebook starts. [Road numbers](courses.json) · [Frozen notebooks](builds.json)

Require at least 374 points and at most one crash on 231277. On 140916 and 669952 require at least the selected score with no additional crash. The eight familiar roads together must rise in points with no more crashes. The sixteen fresh roads must hold or improve both totals and preserve every clean run. Score each road by its best pictured life. Verify identical cameras and controls through the first crash decision, or through the finish of a clean run. Each driver must answer 599 decisions and receive 2,396 camera frames. Retain any incomplete original and allow one paired repeat. Report where the rule actually rejected a turn. Before selecting a notebook, require the installed tests, the other stock games, the full four-game organizer opening circuit and both save layouts.
