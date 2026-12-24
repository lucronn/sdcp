# Read the partial row in the racing car

On the same road the selected car turned left on Ubuntu and right on Mac. Eleven pixels in its health indicator accounted for the difference. Giving Ubuntu the right turn once let it finish at 670 without a crash. [Prior experiment](../break-the-five-crash-loop/first-turn/)

This contestant measures the visible dark and blue endpoints of each of eleven columns across the car. A partly blue pixel counts for the proportion it shows. The change applies inside a located, partly filled car. A missing endpoint, an orange obstruction or the edge of the picture keeps the existing reading. The ordinary planner chooses every move. [Notebook change](planner.patch)

## Registered road test

Run both notebooks for two minutes on road 523103, the four-crash road 210092, the 680-point clean reference 259721, and eight new roads. Alternate which notebook goes first. Repeat the target on Apple Silicon in reverse order. Compare native camera frames, actual replies, printed crash scores and total points across lives. Keep any incomplete pair and allow one paired repeat. A comparable Ubuntu race has all 599 replies and 2,396 pictures, with identical inputs until the changed move takes effect. [Roads](courses.json) · [Frozen notebooks](builds.json)

Require fewer crashes and higher total points on the target, no loss in best life or total and no extra crashes on each other road, and 680 with zero crashes on the clean reference. Require a higher best life or total, or fewer crashes, on at least one distinct new road. A passing candidate must also pass the four standard practice games and both notebook save layouts before selection.
