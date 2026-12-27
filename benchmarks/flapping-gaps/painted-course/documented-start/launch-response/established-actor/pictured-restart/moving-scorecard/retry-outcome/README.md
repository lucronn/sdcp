# Check what the game did with the retry

On the July 14 Mac course the previous player lost at zero and spent the rest of the minute on Game Over. Six clear pixels separated the two printed words on the 480-pixel camera thumbnail. The letter-grouping pass bridged that space. Reading the two shapes on either side produced a second life worth **five gates**. Both live players saw identical pictures up to the first changed decision at **5.40 seconds**. [Watch the full minute](https://lucronn.github.io/sdcp/#replay-3e9b46c6b9f08fb1) · [Original Mac input and score changes](mac-results.json)

The narrower-space-only player later pressed Space at **23.00 seconds**. The organizer accepted it. The same scorecard remained on camera for the rest of the minute. With the outcome check, the first changed input between those two otherwise identical five-point flights came at **24.00 seconds**. The game accepted that second press at frame 481 and returned to its title at frame 485. A new zero was visible at frame 493. The third life earned zero. [Matched intervention and receipts](second-press.json) · [Pictures around the original failed retry](../closer-words/retry-sequence.jpg)

The controller reads two adjacent words from a common foreground color. If horizontal letter grouping joined the words, it checks a distinct empty interval within the original ink. It requires both words to reappear at the same position in two camera pictures. A later retry requires an earlier receipt, a one-second wait and another positive two-picture reading. [Implementation](flap_flight.py) · [Frozen Linux comparisons](protocol.md)

## Ubuntu and the private Kaggle copy

The two players returned identical actions on all four live Ubuntu courses. The final player kept the earlier reader's two July wins. On the new September 4 course both players lost at one, read the scorecard, and passed **13 gates on the next life**. On September 17 both passed **16 gates in one life**. Each pair matched on every camera frame, including the losses. The eight runs returned all 2,092 decisions across 8,368 pictures. [Eight live runs](ubuntu-results.json) · [Ubuntu build and organizer run](https://github.com/lucronn/sdcp/actions/runs/52028658212)

| Ubuntu course | Lives with the two-word reader | Lives with the final notebook |
| --- | --- | --- |
| July 2, 60 seconds | 4, 4, 1, 7 | 4, 4, 1, 7 |
| July 14, 60 seconds | 1, 4, 3, 7 | 1, 4, 3, 7 |
| September 4, new, 45 seconds | 1, 13 | 1, 13 |
| September 17, new, 45 seconds | 16 | 16 |

The downloaded private Kaggle notebook reproduced all 596 starter-game pictures and controls. Both installed builds passed 984 tests. The new player also matched all 448 archived August controls, 2,386 older flight controls and 1,192 controls in other games. In six additional recordings the first changed input, where one occurred, was a retry on a pictured Game Over sign. Those four recordings establish the frame of the changed decision; the subsequent performance was measured in the live pairs above. [Starter-game check](kaggle/starters.json) · [August request replay](august-replays.json) · [Older games](regressions.json) · [Four first differences](prior-changes.jpg)

Run `python3 qualification.py` in this directory to check the published comparisons. To recount the Ubuntu cameras, restore the [release archives](https://github.com/lucronn/sdcp/releases/tag/confirmed-flight-retry) and run `score_pairs.py ubuntu CAMERAS KIT OLDER_UBUNTU OLDER_MAC SPLIT_WORD_CAMERAS CANDIDATE REFERENCE_CAMERA`. Use the preceding moving-scorecard archive for SPLIT_WORD_CAMERAS and the returning-title July 2 revised camera for REFERENCE_CAMERA. [Pinned archive digests](archives.json) · [Qualification result](qualification.json)
