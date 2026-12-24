# One more outward tick in Off Line

A 50 ms tap on practice road 606925 took a car from 313 to 346 points on its first life. This notebook lets the racer choose the tap while playing. It reuses the car, orange rectangles and scrolling speed it has already read from the screen. When a damaged car plans to move sideways once and then down three times, it checks whether a second sideways move would clear the pictured corner. [Original camera experiment](../two-crashes-on-606925/) · [Participant change](planner.patch)

## Registered races

Both drivers get two minutes on each road. Start with the 313-point road and the clean 680-point reference. Use the eight distinct, previously unused six-digit draws from Python `Random(202612232152).randrange(100000,1000000)` in the published order. Alternate which notebook plays first. Each race must return 599 decisions and 2,396 pictures. Keep incomplete pairs and allow one paired repeat per affected road. Check each player's own controls against its camera and both cameras up to the first changed turn. [Frozen notebooks](builds.json) · [All ten road seeds](courses.json)

For the target, require a first life of at least 346 points, a later first crash than 55.40 seconds or a clean finish, and at most one crash. The clean reference must stay at 680 with zero crashes. On the eight new roads, require no individual loss in best-life score or increase in crashes, plus a score gain or fewer crashes on at least one road where the rule changes play. A positive result moves the candidate to the standard games and save checks before changing the practice download. [Selected notebook](https://github.com/lucronn/sdcp/releases/tag/maze-reader-before-play)
