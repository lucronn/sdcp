# Keep height on costly clear turns

The stripe driver took one wider turn at 4.80 seconds and finished a road it had crashed on 21 times. On a second road, borrowing the wider turn at 87.00 caused the crash. The first turn added an up press. The second added a down press. Across 52 distinct earlier pictures, only four wider escapes that cost scoring time added net downward steering. [Two live exchanges and the recorded keys](../rejoined-turn-exchange)

This candidate keeps the previous collision and scoring checks. When giving up scoring time to clear a sustained brush, it takes the wider path only if its down presses minus its up presses do not exceed the ordinary path's. The participant uses the visible road and its queued steering. [Participant patch](planner.patch)

On the two old histories it chose the wider turn at 4.80 and the stripe turn at 87.00. At 87.20 it chose different replies on the two histories, consistent with the different keys already queued. Its packaged notebook rebuilt exactly, loaded all six native helpers and passed 767 tests. It also reproduced all 746 archived moves on three stock game openings and Hextris. [Other games](other-games.json) · [Measured replies](camera-choices.json) · [Package](package.json) · [Source and notebook identities](builds.json)

## Registered comparison

Give the selected contest notebook and the candidate two minutes each on four familiar roads and eight previously unopened roads. Alternate which notebook starts. Draw new road numbers with Python Random seeded with 202612231740, skipping numbers already in a published racing course list and any duplicates. The first eight draws were already registered. [Twelve courses](courses.json)

Require all 599 decisions and 2,396 frames, matched opening layout, pictured scores and original organizer receipts. Preserve the originals and allow one paired repeat for any clock miss. To advance, require clean finishes on all four familiar courses with no lower best life than the selected notebook on any. On the fresh roads require at least as many total best-life points, no added crashes and no clean finish lost. Later qualification covers the remaining familiar roads, other games and the stock organizer.
