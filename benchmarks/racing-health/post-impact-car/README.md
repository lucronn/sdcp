# Can the racer find its car after a hit?

On road 680443 the selected racer lost sight of the car under orange particles twice. Holding right longer let it recover, but the winning duration differed between lives. On four post-impact pictures a one- or two-pixel change in the horizontal reading reversed its next steering choice. [Seven live steering experiments](../right-turn-clearance)

The candidate uses the last car position and already queued keys to bound a small search. To accept a horizontal center it must find the two current edges of a 16-pixel car on at least three scan lines. It also needs a dark upper edge and colored pixels near the lower edge with clear exterior. When several centers fit, the ordinary reader decides. When the ordinary reader loses the car, the candidate requires surviving dark and colored bands and counts confirmed fill rows. [Reader change](planner.patch) · [Frozen notebooks](builds.json)

## Registered live test

Race both full notebooks for two minutes on the repeated-crash road (680443), the other known crash road (600198), and Z3, S, T and V. All six layout fingerprints must match the previous qualification. Require a higher best-life score and fewer crashes than the selected racer on 680443. Require an equal or higher score and no extra crashes on each other road. Every pair needs a complete 599-decision clock per entrant. Retain every first attempt. One paired repeat is allowed only for an incomplete clock. If the first stage passes, qualify all 30 prior roads, eight unopened roads, the three other stock games, the installed package and both notebook save layouts before selecting the entrant. [Prior 30-road qualification](../camera-road-horizon/qualification.json)
