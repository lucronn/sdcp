# An earlier turn on the five-crash road

On practice road 523103 the selected notebook repeated its last 20 steering decisions before each of five crashes. Each life ended at 114 points. The driver requested a right turn that was due one tick after impact. [Five recorded approaches](../one-more-outward-tick/repeated-approach.json)

The driver already turns away from an orange edge grazing a descending car. The candidate also handles a square that overlaps the car by up to one lateral step when its visible fill is half or less. It projects the moves the game already accepted and checks the space the sideways move would occupy. A blocked escape, conflicting directions or unconfirmed scrolling leaves the original move in place. The tested change is three lines in the selected participant. [Driver patch](planner.patch) · [Notebook identities](builds.json)

## Registered comparison

Both notebooks race for two minutes on the five-crash road, the four-crash road 210092, the clean 680-point road 259721 and eight new roads. The fresh seeds are distinct six-digit draws from Python `Random(202612242110)` excluding prior road registrations. The roles alternate which runs first. A comparable race needs all 599 decisions and 2,396 pictures plus a matched camera and control prefix through the first change. Keep incomplete recordings and allow one paired repeat per affected road. [Roads and run order](courses.json)

Require a later first crash and a first-life score above 114 on the target, with fewer than five crashes during the full two minutes. On each other road, protect the selected best-life score and crash count. Keep 680 and zero crashes on the clean reference. Require a higher score or fewer crashes on at least one new road with a verified steering change. A candidate passing all checks must also pass the standard practice games and notebook save checks before selection. [Selected notebook](https://github.com/lucronn/sdcp/releases/tag/maze-reader-before-play)
