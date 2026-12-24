# One slow reply shifted the end of a ten-minute maze

The local contest entry reached the end at **9,102**. The flower-then-stairs candidate held **9,225** on four successive decisions and saw **9,348** on its final decision. The candidate received all 2,999 turns. The control missed five at 433.6–434.4 seconds. Both games drew all 12,000 frames. The local pair failed the registered comparison, so the dedicated Mac repeat determines the release decision. [Scorecard](scores.json) · [Original camera download](archive.json) · [Restored scorecard check](verified.json) · [Dedicated repeat](https://github.com/lucronn/sdcp/actions/runs/51480276992)

At 433.4 seconds the control sent a wait command. Its round trip took **983.5 ms**. The earlier control answered the same picture and move in **27.4 ms**. The local candidate answered it in **7.9 ms**. The next 827 local control turns had zero exact picture-and-move matches at the earlier control's game times. Comparing each against the picture one second earlier matched 814, including every one of the final **808**. The five omitted scheduled turns still count as missing. [Watch the 22-second replay](five-missing-turns.mp4#t=0.1) · [Original timings](turn-diagnosis.json) · [Clock alignment](gap-alignment.json)

In three fresh processes the selected participant reproduced every one of the 2,167 original moves through that wait command. Timing the decision itself on the Mac gave **4.3–5.1 ms**, with a median of **4.5 ms**. The live run measured the whole round trip and had no separate participant timer, so the source of its delay is unresolved. [Individual timings](relay-replays.json) · [Participant replay code](../relay_replay.py)

At 596.2 seconds the candidate stepped up with the exit one step to its right. It returned to the exit, reached floor 75 at 597.4 seconds, picked up a nutrient for 9,225 points at 599.0 and reached floor 76 on the final decision. Its 2,360 distinct JPEGs contained 1.11 GB of picture data. Sharing identical files with the first recording left **28 new pictures, 13.5 MB**. [Closing decisions on the original pictures](closing-moves.json) · [Live storage measurement](storage.json)

With the practice Python dependencies and Zstandard installed, run the following from this directory against the two public archives. The program derives the one-second shift from the missing frame numbers.

```sh
python align_gap.py january-cameras.tar.zst mac-local-january-flower-pair.tar.zst --check gap-alignment.json
```
