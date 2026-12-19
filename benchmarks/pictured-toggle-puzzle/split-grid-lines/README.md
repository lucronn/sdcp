# The same board, from zero clicks to 31

The previous player waited through 14 observations of this 5 × 5 puzzle. The new player received the **identical opening image**, down to the cursor covering seven pixels of a grid line. It used the line it could see on either side, learned what its clicks changed, and finished in **31 moves**. The public VM recording shows the counter go from zero to 31 and all 25 squares light up. [Watch the 37-second replay](replay.mp4) · [Public viewer measurements](spectator-result.json)

| Registered game | Clicks | Result shown by the game | Whole-board predictions correct |
| --- | ---: | --- | ---: |
| Repeat, random neighbors | 31 | Completed | 8 of 8 |
| Fresh, fixed neighbors | 36 | Completed | 15 of 15 |
| Fresh, random neighbors | 36 | Completed | 13 of 13 |

The two fresh boards started with different squares lit. One uses a fixed neighborhood for a click, the other uses a pattern that varies by tile. The player learned both by trying moves and checking the pictures. The previously selected contest notebook waited on all three openings. The preceding puzzle trial also waited on the repeat, and asked for a click on each fresh opening. I replayed those openings through both older contestants. Their full play on the two fresh boards is unmeasured. [Original boards, controls and completion messages](results.json) · [Protocol published before play](protocol.json)

An independent viewer saw 14 squares lit on the fresh fixed board and 13 on the fresh random board before the first click. The last picture of each showed all 25 squares lit and a move counter of 36. The two pairs of cropped pictures cover 39.67 and 41.12 seconds. [Fixed board](fresh5fixed/spectator-ends.tar.xz) · [Random board](fresh5random/spectator-ends.tar.xz)

## What the player knew before it clicked

On 36 clicks, the player had already tried the tile and observed its effect. Its predictions matched **all 25 squares, all 36 times**. For 31 clicks the recording contains two settled views before the next click or end of play. Half of those confirmations came within **0.91 seconds** of the prediction. In the move below five squares changed. [Timestamped prediction and original pictures](repeat5/take1.tar.gz)

![Actual board before the click, the whole-board prediction and the later game picture](forecast.png)

The host selected a 248 × 248 native crop around the visible game. The contestant found the grid inside it. The repair checks that both pieces of a partly covered line lie at the same coordinate and together span at least 85 percent of the board. Erasing either half, moving one half aside or enlarging the gap made it wait. [Two original failures and ten missing-evidence checks](borders.json)

## Reproduce the result

Run `python check_borders.py` and `python check_games.py` with Pillow and NumPy. Run `python ../read_status.py repeat5 fresh5fixed fresh5random` with Tesseract to read the game's final messages. `python check_spectator.py repeat5` reads the original public viewer crop at both ends. `python spectator.py render repeat5/spectator.tar.xz replay-copy.mp4` rebuilds the clip with FFmpeg and Pillow 10.1 or later. [229 timed viewer observations](repeat5/spectator.tar.xz) · [Frozen notebook identity](identity.json)

These three games come from Simon Tatham's Flip. The official four-game practice circuit measures compatibility separately. [Open upstream game](https://www.chiark.greenend.org.uk/~sgtatham/puzzles/js/flip.html) · [Contestant qualification](../animated-flips/qualification-plan.md)

The regular notebook builder reproduced the frozen contestant byte for byte on both hosts. All **346 tests** passed on each. I used the same project sources and fixtures on the Mac and in an isolated Linux build because the VM's existing source checkout had an older builder. Each machine used its own native libraries. [Mac build](mac-build.json) · [Linux build](linux-build.json)


The first Linux practice delivered 591 of 596 scheduled turns. The contestant received all 149 Cavebots turns and chose the same action as the selected player on all 149 matching pictures. The organizer accepted every returned action. Racing missed two turns, the maze missed two and the flight game missed one. [Four game outcomes and original timing evidence](linux-circuit/results.json) · [Same-date, same-picture comparison](linux-circuit/comparison.json)
