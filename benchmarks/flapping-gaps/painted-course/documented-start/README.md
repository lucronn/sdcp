# Reading the flight game's start key

The release and the first experimental notebook spent two whole games on a moving title screen. Each opening showed a bird and the instruction to press Space. The flight controller now uses the participant's existing start-binding parser when the public instructions explicitly give start and flap the same key. A visible bird with no gate in view is enough to send that key once. On April 19 the release waited through all 149 turns. The revised notebook started at **0.20 seconds** and scored its tenth gate at **28.20 seconds**. [Watch the full side-by-side](../../../../media/practice-demos/painted-flight/ten-gates.mp4) · [Source change](apply.py) · [Original score transitions and controls](results.json)

| Mac practice course | Selected | Shared start key |
| --- | ---: | ---: |
| April 8, known title failure | 0 | 4 |
| April 19, second registered course | 0 | 10 |
| April 30, untouched until after the repair was frozen | 0 | 0 |

All six recordings delivered **149 decisions and 596 pictures**. On April 30 the revised participant started on its first turn. At 0.40 seconds the actor detector chose the white cloud at the left of the court. The search stayed at that horizontal position, missed the yellow bird and sent no further flap. The selected notebook stayed on the title screen. The three-gate requirement failed on this course. The contest-practice download remains the shared-reader release. [See the mistaken selection in the two original frames](missed-bird.png) · [Recorded coordinates](opening-readings.json) · [Criteria frozen before the untouched course](https://github.com/lucronn/sdcp/tree/3c38bcae/benchmarks/flapping-gaps/painted-course/documented-start)

The installed experiment passed **970 tests**. On the same 1,192 archived organizer requests from eight games, the selected and experimental endpoints returned identical actions. The sample includes all four public starter games, two memory episodes, a column puzzle and a warehouse puzzle. Each endpoint stayed open through the entire eight-game sequence. [Per-game results and request digests](mixed-results.json) · [Published eight-game camera](https://github.com/lucronn/sdcp/releases/tag/mixed-camera-replay) · [Installed tests](installed-tests.txt)

The score reader runs outside both players. The [ten pictured reference digits](../counter-examples.png) come from the original game cameras. Six came from the development recording and four were transcribed after the April 19 flight. [Source-frame timestamps and digests](../counter-examples.json) · [Recount these results from the archived pictures](../)
