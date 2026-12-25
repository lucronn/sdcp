# A deadline for the racing driver

## Eight live races

On **9 new pictures** taken from live driving, GPT returned a valid move within 1.5 seconds on **2/9** screenshot turns and **7/9** turns with SDCP road measurements. Median response time was 2.12 and 1.19 seconds, respectively. The new pictures came from 9 five-second windows on seed A and 0 on seed B. [Inspect the nine pictures, model inputs and replies](https://lucronn.github.io/sdcp/road-test/?sample=fresh#turn-9)

| One-minute race | Screenshot peak | SDCP peak |
| --- | ---: | ---: |
| Seed A, pair 1 | 83 | 84 |
| Seed A, pair 2 | 46 | 23 |
| Seed B, pair 1 | 64 | 46 |
| Seed B, pair 2 | 81 | 84 |

![The eight peak scores read from original game pictures](score-cards.png)

Across the four pairs, the screenshot peaks added to **274** and the SDCP peaks to **237**. SDCP won 2 of four pairs. The comparison missed the published rule for a driving improvement. On seed A the totals were 129 with screenshots and 107 with SDCP. On seed B the totals were 145 with screenshots and 130 with SDCP.

The race kept running during inference. Across all live turns, the median time to receive a reply was 1.71 seconds with screenshots and 1.04 with SDCP. Median game-clock delay to an accepted reply was 1.80 and 0.90 seconds, including a no-op when the model returned malformed text. For legal moves the equivalent medians were 1.80 and 0.80 seconds. The game recorded all 9,600 frames. Each driver had 1,196 scheduled opportunities to receive an observation across its four races, one every four frames. Screenshots used 91, measurements used 47, including the common starts. 4 screenshot replies and 3 SDCP replies missed the episode end. On seed B, GPT took 95.9 seconds to return its first move with SDCP. The one-minute race ended before the move could be applied.

A steering program reached two consecutive result-card pictures on 6 screenshot turns and 2 SDCP turns. In the pictured example the driver saw the road at 12.2 seconds. Its arrow key went down on a 14-point finish screen at 13.65 seconds. [Complete outcome and receipts](results.json) · [New live picture pairs](fresh-results.json) · [Next experiment](https://github.com/lucronn/sdcp/issues/10)

[![First 15 game seconds from the first live pair](../../media/held-out-racing.jpg)](https://github.com/lucronn/sdcp/raw/refs/heads/main/media/held-out-racing.mp4)

Run `python3 benchmarks/held-out-racing/verify.py` to check each original picture, applied key and score. Run `python3 benchmarks/held-out-racing/fresh.py` to reproduce the additional sample from the live recordings. The eight peaks are game-screen scores from local practice.

## The original timing test

I gave the same GPT 1.5 seconds to return a valid move. It beat the deadline on **16 of 24 screenshot turns** and **23 of 24 turns with SDCP’s road measurements**. Median response time was **1.38 seconds** with screenshots and **0.78 seconds** with measurements. All 48 replies were legal.

The two published seeds produced identical pictures at all twelve scheduled frame numbers. Eleven of those twelve distinct pictures also appeared in the first study. The clock measurements are real. The picture bank offers one new view of the road. I kept the published sample and fixed a separate check using new pictures from live driving. [Every timed reply](matched-results.json) · [Additional sampling rule](https://github.com/lucronn/sdcp/issues/9#issuecomment-7832994439)

With Python and Pillow installed, run `python3 benchmarks/held-out-racing/matched.py` from the repository root to recreate the paired observation bytes and count the valid replies before the deadline. [Original pictures and answers](matched) · [Published protocol and live progress](https://github.com/lucronn/sdcp/issues/9)

## What the first different replies did

On the first seed both programs steered right for four frames. They scheduled the turn back left for different times. Both runs reached the same **13-point** finish screen before either program pressed a different key. On the second seed the programs both released the keys. Every picture through frame 100 matched there too. The two seed recordings themselves differed on 327 of 1,200 reference frames. [Paired replays and source-picture counts](choice-results.json)

Run `python3 benchmarks/held-out-racing/verify.py --same-picture` to recheck the live input receipts, held keys and original game images in those controlled replays.

## A steering move arrived on the finish screen

In the first live pair, the screenshot driver scored 83 and the SDCP driver scored 84. On one turn the screenshot driver saw the road at 12.2 seconds and the game received its steering program at 13.6. By then the screen was asking for Space to start the next attempt. The arrow key went down on the result card. [Original pictures and applied input](stale)

![Original road and result screen at observation and application](stale/comparison.png)
