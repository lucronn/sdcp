# The moving scorecard

On two one-minute Ubuntu courses the outgoing notebook lost, saw a Game Over sign, and kept skipping while clouds moved behind it. The heading matched the final picture for **44.65 seconds** and **52.05 seconds**. Every adjacent JPEG changed. Reading the two adjacent words in a shared foreground color recovered the documented retry. On the July 14 course the player went from a best of one gate to seven in a single life. [Original heading measurements](../ending.json) · [The three fade-in readings](early-readings.jpg) · [Frozen test conditions](protocol.md)

| Live Ubuntu course | Previous lives | Revised lives | Best in one life |
| --- | --- | --- | --- |
| July 2, 60 s | 4 | 4, 4, 1, 7 | 4 → 7 |
| July 14, 60 s | 1 | 1, 4, 3, 7 | 1 → 7 |
| August 3, unopened, 45 s | 13 | 13 | 13 → 13 |
| August 15, unopened, 45 s | 3 | 3, 7, 0, 0 | 3 → 7 |

All eight games delivered every one of their 2,092 decisions and 8,368 original pictures. The two July comparison runs each matched all 1,196 pictures and 299 controls from the preceding experiment. The August 15 players first differed at **14.40 seconds** on the same Game Over picture. The new player scored seven during its second life. [Watch the whole August 15 course](https://lucronn.github.io/sdcp/#replay-8ec739a0282419b1) · [Per-life score changes, input receipts and heading boxes](ubuntu-results.json) · [Ubuntu organizer run](https://github.com/lucronn/sdcp/actions/runs/52027863449)

The reader found both words on all 485 original July decisions with the fully drawn heading. Three earlier positives showed the same words fading in. The installed notebook passed 980 tests on both platforms and retained 2,386 older flight controls and 1,192 mixed-game controls. Its private Kaggle download reproduced all 596 starter-game pictures and controls. [Original camera readings](heading-reads.json) · [Older games](regressions.json) · [Kaggle starters](kaggle/starters.json)

On Mac, the July 14 pair matched all 1,196 pictures and remained at zero. There were six clear pixels between the printed words in the 480-pixel thumbnail. The reader's horizontal grouping joined them. The follow-up recovers that space before reading either word. [Mac recording results](mac-results.json) · [Follow-up and full Mac video](retry-outcome/)

To reproduce the Ubuntu comparison, build from the returning-title source using `build.py` and restore the released Ubuntu camera archive. Run `measure.py ubuntu CAMERAS KIT OLDER_UBUNTU OLDER_MAC PRIOR_CAMERAS CANDIDATE` with the painted-flight reference digit photographs and the preceding returning-title camera archive. [Experimental notebook and cameras](https://github.com/lucronn/sdcp/releases/tag/moving-flight-scorecard) · [Archive digests](archives.json)
