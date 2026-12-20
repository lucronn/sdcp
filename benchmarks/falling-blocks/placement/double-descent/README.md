# Two taps and a falling piece

At frame 64 the Mac player had just seen an individual Down tap move the piece one row. It requested two taps. The game applied that request at frame 68. The old player's next four pictures show a single row of movement at frame 69. The new player's show two, at frames 70 and 72. Each frame is 50 ms. [Watch the 20-second comparison](descent.mp4) · [Check the pictures and input receipts](measure_drops.py)

![The same orange piece on the same board. At 3.60 seconds the updated player is one row farther down.](first-double.png)

The organizer draws the board before applying the input on a decision frame. Its held-key report is taken afterward. The first prototype required the Down key to be released and repeated all 899 original decisions on each host. A second prototype explicitly released the held key, but treated that receipt's picture as evidence of movement. The final version waits one more picture and can measure what happened after the individual tap. [Archived opening and negative cases](fork.json) · [Final controller change](confirmed/double-descent.patch)

## Pictured rows over three minutes

| Player | Mac · seed 1417771198 | Linux VPS · seed 2486837965 |
| --- | ---: | ---: |
| Installed notebook | 10 | 7 |
| Release before tapping twice | 5 | 4 |
| Wait for a post-input picture | 6 | 4 |
| Also recognize the newly landed piece | 10 | 7 |

The original, fully released-key prototype cleared 10 rows on each host on the duplicate seed. The release-first repeat on that seed cleared 5 on Linux and answered 898/899 calls. The main table uses the separate Linux seed. [First four games](initial.json) · [Cross-host repeat](repeat.json) · [Release-first games](release-first.json) · [Confirmed-tap games](confirmed.json) · [Recovery games](reacquire.json)

The confirmed-tap notebook ended the Mac game with 30 placed pieces and seven covered holes. The installed notebook also placed 30, leaving one covered hole. The new pile reader recovered four rows on the Mac, tying the installed player. The tie missed the registered requirement to improve both boards, so the installed notebook stayed selected on both hosts. [Recovered stall and 14-second replay](reacquire/) · [Selection checks](reacquire/qualification.json) · [Installed notebook on both hosts](selection.json)

## How the games were compared

Every game lasted three minutes at 20 frames per second, with one decision every four frames. The player received the anonymous game description, controls, JPEGs and ordinary organizer receipts. The independent referee reconstructed a clear by locating the old pile, the four moving cells and the board after the completed rows disappeared. These practice boards have no organizer score reader. [Row reconstruction](../check_games.py) · [Original protocol](https://github.com/lucronn/sdcp/issues/54)

Changing the calendar date produced the same board on Mac and Linux. All four original runs used seed 1417771198. They are repeatability evidence. The holdout used a publicly registered seed salt and both Linux receipts must report seed 2486837965. [Seed correction](https://github.com/lucronn/sdcp/issues/54#issuecomment-7890915009) · [Practice command and repeatability check](practice-seeds/)

Each candidate had to clear more rows on both seeds, at least 15% more in total, survive at least as long, answer all 899 requests per game, and finish with zero refused, dropped or replaced inputs. Both ordinary project suites and a compatible four-game circuit were required for release. [Registered timing correction](https://github.com/lucronn/sdcp/issues/54#issuecomment-7890928476) · [Mac builds](mac-build.json) · [Linux builds](linux-build.json)
