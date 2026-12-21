# Did the pointer arrive before the click?

On December 7 I paused the regular pointer updates on a Linux test desktop. The old worker waited until it timed out on a move, a click and a scroll. I changed it to ask the compositor where the pointer had arrived. Across two runs of each operation, the answer came back **25–30 ms after the final mouse movement**. The measurement ends when SDCP sees the pointer at its destination.

| Independent display capture | What the kernel recorded | What the monitor showed |
| --- | --- | --- |
| [Pointer location confirmed](pointer/accepted-click.mp4) | Arrival at 26.48 ms, then one press and one release | The eight-pixel mark appeared in four frames |
| [Location update withheld](pointer/withheld-click.mp4) | Three location requests and zero button events | The button stayed clear in all 15 frames showing the test |

The monitor recorded eight frames per second. The millisecond timing comes from the input trace. The first two capture attempts used a headless display. Their files are included for inspection. Only the pair above shows what happened on the desktop. [First capture, accepted](pointer/headless-1-accepted-click.mp4) · [First capture, withheld](pointer/headless-1-withheld-click.mp4) · [Second capture, accepted](pointer/headless-2-accepted-click.mp4) · [Second capture, withheld](pointer/headless-2-withheld-click.mp4)

Run `python3 verify.py` in this directory with FFmpeg installed to compare the two button recordings with their kernel events. [Accepted input trace](pointer/accepted-click-receipt.json) · [Withheld input trace](pointer/withheld-click-receipt.json) · [Measurements and image bounds](measurements.json)

## Whole desktop tasks

The scrolling task had three stages. The agent had to follow the shapes down, follow them up and detect when they moved apart. Both versions finished three of the same five layouts. The original completed 13 of 15 stages and the revision completed 12. On three fresh layouts the revision completed five of nine stages. Each link below shows one complete recording and the number of stages verified.

| Trials | Finished layouts | Verified stages | Individual recordings |
| --- | ---: | ---: | --- |
| Original | 3/5 | 13/15 | [1 (3/3)](tasks/original-1.mp4) · [2 (3/3)](tasks/original-2.mp4) · [3 (3/3)](tasks/original-3.mp4) · [4 (2/3)](tasks/original-4.mp4) · [5 (2/3)](tasks/original-5.mp4) |
| Revised | 3/5 | 12/15 | [1 (3/3)](tasks/revised-1.mp4) · [2 (3/3)](tasks/revised-2.mp4) · [3 (1/3)](tasks/revised-3.mp4) · [4 (2/3)](tasks/revised-4.mp4) · [5 (3/3)](tasks/revised-5.mp4) |
| Fresh layouts, revised | 1/3 | 5/9 | [1 (0/3)](tasks/fresh-1.mp4) · [2 (3/3)](tasks/fresh-2.mp4) · [3 (2/3)](tasks/fresh-3.mp4) |
| Extra traces, original | 2/3 | 6/9 | [1 (3/3)](tasks/diagnostic-original-1.mp4) · [2 (3/3)](tasks/diagnostic-original-2.mp4) · [3 (0/3)](tasks/diagnostic-original-3.mp4) |
| Extra traces, revised | 2/3 | 7/9 | [1 (3/3)](tasks/diagnostic-revised-1.mp4) · [2 (1/3)](tasks/diagnostic-revised-2.mp4) · [3 (3/3)](tasks/diagnostic-revised-3.mp4) |

Three follow-up runs isolated a failed indicator reading. All three stopped. The last one verified seven 30-pixel sections before the final section timed out. [First diagnostic](tasks/indicator-diagnostic-1.mp4) · [Second diagnostic](tasks/indicator-diagnostic-2.mp4) · [Third diagnostic](tasks/indicator-diagnostic-3.mp4)

Both document lookups found the requested answer across two applications after 12 wheel inputs each. In the dispatch run the pass changed from Delta to Amber while the pointer was over the release button. The agent reread four fields and withheld the release. [First lookup](tasks/document-lookup-1.mp4) · [Second lookup](tasks/document-lookup-2.mp4) · [Watch the dispatch pass change](tasks/dispatch-pass-at-hover.mp4)

The scorecard includes every assigned scroll outcome and the original trace hashes. The archive manifest records the source and SHA-256 of each video. [Per-trial measurements](measurements.json) · [Recording manifest](../archive-recordings.json)
