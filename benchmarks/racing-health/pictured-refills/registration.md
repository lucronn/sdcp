# Does distinguishing the score from blue refills help the driver?

Start with the current contest release. Change only the healing map inside the existing scoreboard reader’s 54 × 16 pixel number strip. Measure a five-pixel margin so visible squares crossing that strip keep their support. The car reader, computer-vision thresholds, route planner and action schedule are unchanged. [Frozen identities](builds.json) · [Entrant patch](planner.patch)

Play two minutes each on F (223607), E (173205) and two unused roads O (467903) and P (479583). Play standard racing for 30 seconds. F, stock and P start with the trial. E and O start with the released notebook. Retain every first attempt and all original pictures, commands and scoring cards.

At complete decision clocks, require no extra crash or lower pictured best on F, E and stock, no extra crash on either fresh road and no loss in their combined best. Require a higher best or fewer crashes on at least one road. A qualifying driver must then preserve results on other recently raced roads, the three other standard practice games and both notebook output layouts. Keep the present release if selection fails.

## Separate cross-host check

Before seeing the five Linux scores, I registered one Mac F trial to compare how long its live commands agree with those of the Linux trial. The earlier Mac baseline used the same released notebook, course, duration and organizer. This comparison is separate from Linux selection. [Timestamped check](https://github.com/lucronn/sdcp/issues/154#issuecomment-7982543903)

## Supplemental F timing check

The first Linux F trial missed the scheduled request at 0.4 seconds. It finished with 652 points and zero crashes. The release had all 599 requests, scored 575 and crashed once. Run one additional F pair, in the same order, with identical frozen notebooks, seed and duration. Preserve both original runs, the selection decision and the supplemental result regardless of its clock or score.
