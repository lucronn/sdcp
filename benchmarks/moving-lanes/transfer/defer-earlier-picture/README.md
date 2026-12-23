# Which river pictures can the player skip?

The revised Frogger reader skipped **380 JPEG decodes** and reproduced all **1,344 moves** on the original three courses on both hosts. Ubuntu decision CPU fell 7.2%, 0.7% and 3.0% on May, July and August. Mac CPU rose 13.2% on May. The release keeps its current reader. [Raw timings and source](https://github.com/lucronn/sdcp/tree/main/benchmarks/moving-lanes/transfer/defer-earlier-picture) · [Two live crossings, four stock games and both saves](https://github.com/lucronn/sdcp/blob/main/benchmarks/moving-lanes/transfer/defer-earlier-picture/qualification.json)

The current picture still updates the traffic history and the hop clock. The challenger waits to decode the oldest picture until the frog can choose another route. Each timing is the median of four alternating fresh-process pairs using the thread CPU clock inside the ordinary participant.

| Course | Original moves | Decodes avoided | Mac CPU saved | Ubuntu CPU saved |
| --- | ---: | ---: | ---: | ---: |
| May | 448 | 191 | -13.2% | +7.2% |
| July | 447 | 72 | +9.4% | +0.7% |
| August | 449 | 117 | +29.9% | +3.0% |

[Mac samples](mac.json) · [Ubuntu samples](ubuntu.json) · [Timing criteria](registration.md) · [Tested source change](reader.patch) · [Independent native run](https://github.com/lucronn/sdcp/actions/runs/51244642172)

On two fresh Ubuntu layouts both players crossed in **9.25 game seconds**, with all 596 pictures matching per pair. The revised notebook passed 696 installed tests and both input layouts. Its 596 controls and decision pictures across the four standard games matched the release. [Optional trial notebook and original native records](https://github.com/lucronn/sdcp/releases/tag/river-earlier-picture-trial)
