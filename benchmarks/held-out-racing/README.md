# A deadline for the racing driver

I gave the same GPT 1.5 seconds to return a valid move. It beat the deadline on **16 of 24 screenshot turns** and **23 of 24 turns with SDCP’s road measurements**. Median response time was **1.38 seconds** with screenshots and **0.78 seconds** with measurements. All 48 replies were legal.

The two published seeds produced identical pictures at all twelve scheduled frame numbers. Eleven of those twelve distinct pictures also appeared in the first study. The clock measurements are real. The picture bank offers one new view of the road. I kept the published sample and fixed a separate check using new pictures from live driving. [Every timed reply](matched-results.json) · [Additional sampling rule](https://github.com/lucronn/sdcp/issues/9#issuecomment-7832994439)

With Python and Pillow installed, run `python3 benchmarks/held-out-racing/matched.py` from the repository root to recreate the paired observation bytes and count the valid replies before the deadline. [Original pictures and answers](matched) · [Published protocol and live progress](https://github.com/lucronn/sdcp/issues/9)

## What the first different replies did

On the first seed both programs steered right for four frames. They scheduled the turn back left for different times. Both runs reached the same **13-point** finish screen before either program pressed a different key. On the second seed the programs both released the keys. Every picture through frame 100 matched there too. The two seed recordings themselves differed on 327 of 1,200 reference frames. [Paired replays and source-picture counts](choice-results.json)

Run `python3 benchmarks/held-out-racing/verify.py --same-picture` to recheck the live input receipts, held keys and original game images in those controlled replays.

## A steering move arrived on the finish screen

In the first live pair, the screenshot driver scored 83 and the SDCP driver scored 84. On one turn the screenshot driver saw the road at 12.2 seconds and the game received its steering program at 13.6. By then the screen was asking for Space to start the next attempt. The arrow key went down on the result card. [Original pictures and applied input](stale)

![Original road and result screen at observation and application](stale/comparison.png)
