# Two steering decisions on the same pictured road

On road 724794 the stripe driver finished with 676 points. The sustained-edge driver crashed at 108.10 seconds and scored 610. Before the crash their roads rejoined for 602 camera frames. They chose different keys at **87.00 and 87.20 seconds** while the roads were still pixel-identical below the score. Which reply changed the finish? On road 669952 the stripe driver crashed 21 times while the edge driver finished cleanly. Its first different turn came at **4.80 seconds**. [Watch the roads rejoin](../clear-the-whole-turn/rejoin.mp4) · [Parent camera and scores](../clear-the-whole-turn/outcome.json)

## Measured finishes

On road 669952, the stripe driver borrowed four key ticks at 4.80 seconds. It finished with **683 points and 0 crashes**, up from **32 points and 21 crashes**. The wider driver, given the stripe driver's opening in return, recorded 656 points and 1 crash. Both drivers chose the remaining 575 replies themselves.

On road 724794, swapping only the 87.00-second reply changed which driver crashed. The stripe driver hit the same crash frame as the original wider driver, at 108.10 seconds. The wider driver finished with 675 points. Swapping both replies produced the same scores and crash times. Swapping only the reply at 87.20 kept the stripe driver clean and moved the wider driver's crash from 108.10 to 109.45 seconds. [Watch the 30-second comparison](turns.mp4)

Within each driver's own history, the entire JPEG and all four incoming camera frames still matched at 87.20. I replayed the decision twice, switching only the queued steering from the other run while keeping the driver's history, picture and all other fields fixed. For both drivers this reproduced the other run's next reply in both directions. The wider driver then matched all 164 later replies from the clean stripe driver. From 87.00 through 119.80, all 657 frames matched below the scoreboard. The scores still differed by one point from earlier play. [Per-frame programs and visible outcomes](results.json) · [Controlled replay of the queued keys](queued_keys.py)

| Road | Reply exchanged | Stripe driver | Wider driver |
| --- | --- | ---: | ---: |
| 669952 | Ordinary | 32 / 21 | 691 / 0 |
| 669952 | 4.80 s | 683 / 0 | 656 / 1 |
| 724794 | Ordinary | 676 / 0 | 610 / 1 |
| 724794 | 87.00 s | 611 / 1 | 675 / 0 |
| 724794 | 87.20 s | 676 / 0 | 613 / 1 |
| 724794 | Both | 611 / 1 | 675 / 0 |

Each cell gives the best score shown in one life and total crashes in two minutes. All 12 retained games delivered 599 decisions and 2,396 camera frames apiece. Every one of the 7,178 ordinary replies reproduced independently, and all ten deliberate replacements reached the game. Two of the first 12 runs each missed a scheduled decision. Both pairs were repeated in full and both originals were kept. The public kit supplied no official raw score and saved zero. The contest download still uses the previously qualified notebook. [Original recordings](https://github.com/lucronn/sdcp/releases/tag/racing-rejoined-reply-records) · [Checksums and native jobs](archives.json) · [Visible scorecards](cards.png)

The two roads also suggest a general rule to test. On the 21-crash road the wider route added an up press. On the second road it added a down press at 87.00. Across 52 distinct earlier pictures where taking the clear route cost scoring time, only four wider plans requested more net downward movement. The next candidate can test giving up stripe time while keeping the car from moving farther back. [All 72 earlier decisions and both sets of keys](vertical-keys.json)

## Registered comparison

Run each frozen parent for two minutes per condition on Ubuntu. On 724794 leave both parents untouched, exchange their replies only at 87.00, only at 87.20, or at both times. On 669952 compare unchanged parents and an exchange only at 4.80. Alternate the starting driver. Each parent processes every new camera and updates its normal state. The diagnostic may replace a reply only on its registered tick and that parent's own full image. The upper score pixels on 724794 differ between parents. Each paired decision shares a byte-identical RGB road crop.

Require a matching parent control, an exact pre-exchange history, four confirmed applied keys per intervention, and 599 accepted decisions with 2,396 pictures per game. Recompute the ordinary parent response at every intervened observation. On every other tick the returned response must match that recomputation. A different queued key can change the ordinary second response when both replies are exchanged. Record it separately. Retain all originals and allow one paired repeat per clock miss. Compare the current life's end, best pictured points, crashes and subsequent matching histories. These fixed-frame probes are diagnostic notebooks. [Registered conditions](suite.json) · [Per-parent pictures and keys](choices.json) · [Exact notebooks](builds.json)
