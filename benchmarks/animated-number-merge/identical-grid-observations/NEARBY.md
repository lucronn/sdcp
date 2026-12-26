# Searching near the last known board during play

When the merge player temporarily loses its grid, it usually searches the full 512-pixel-wide picture. This probe first reads the current digits at the last confirmed positions. If all 16 are readable, it independently locates a grid in that neighborhood and reads its digits on the original picture. Both readings must agree. Any failed check falls back to the full search. A pending two-frame recovery continues normally. This change was applied to the selected movement-instructions player in the replay process.

Time six alternating pairs of fresh processes running the identical camera requests. The original camera and the two replay processes must agree on every response. Each of the four cameras must save at least 5% of whole-player CPU on Ubuntu. The Mac and Ubuntu cameras for each seed are separate performances of the same game. In each original Ubuntu run one request missed its response deadline. The replay therefore contains 148 recorded turns per Ubuntu game and 149 per Mac game. Clocked intervals cover the participant decision only. [Conditions posted before running Ubuntu](https://github.com/lucronn/sdcp/issues/240#issuecomment-8082009275) · [Four Ubuntu jobs](https://github.com/lucronn/sdcp/actions/runs/51881397429)

| Timing host | Camera recorded on | Seed | Recorded turns | Replies matching the recording | Whole-player CPU saved |
| --- | --- | ---: | ---: | ---: | ---: |
| Ubuntu | Mac | 437009324 | 149 | 149 | 3.34% |
| Ubuntu | Mac | 2491628623 | 149 | 149 | 4.62% |
| Ubuntu | Ubuntu | 437009324 | 148 | 148 | 4.04% |
| Ubuntu | Ubuntu | 2491628623 | 148 | 148 | 4.83% |
| Mac | Mac | 437009324 | 149 | 149 | 5.95% |
| Mac | Mac | 2491628623 | 149 | 149 | 5.64% |

The two code paths agreed on all 594 requests replayed on Ubuntu. The four Ubuntu runs used 3.34% to 4.83% less decision CPU. All four fell short of the 5% target. The initial two Mac measurements were 5.38% and 5.64%. The table reports the repeat with the published probe. These are replay measurements. The prototype has not played a new live game.

A separate sensor check read all 16 tiles at the last confirmed positions during the first five archive replays. It recovered the ordinary board values on 199 such requests. The complete layout coordinates, including estimated pitch and tile size, agreed in only 78 of them. I also translated 12 actual pictures from the first Mac game through 12 offsets each. Reading at the old coordinates worked on 28 of 144. The full detector recovered all 144 boards. [Old-position read check](nearby-checks/previous_position.py) · [Translation control](nearby-checks/translate_position.py) · [All sensor readings](nearby-checks/readings.json.gz)

[Exact probe](nearby_probe.py) · [Paired runner](time_nearby.py) · [Every measurement](nearby-results.json)
