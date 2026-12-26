# Reading the flight game's start key

The release and the first experimental notebook spent two whole games on a moving title screen. Each opening showed a bird and the instruction to press Space. The flight controller now uses the participant's existing start-binding parser when the public instructions explicitly give start and flap the same key. A visible bird with no gate in view is enough to send that key once. On April 19 the release waited through all 149 turns. The revised notebook started at **0.20 seconds** and scored its tenth gate at **28.20 seconds**. [Watch the full side-by-side](../../../../media/practice-demos/painted-flight/ten-gates.mp4) · [Source change](apply.py) · [Original score transitions and controls](results.json)

| Mac practice course | Selected | Shared start key |
| --- | ---: | ---: |
| April 8, known title failure | 0 | 4 |
| April 19, second registered course | 0 | 10 |
| April 30, untouched until after the repair was frozen | 0 | 0 |

The April dates are organizer inputs used to generate reproducible practice courses.

All six recordings delivered **149 decisions and 596 pictures**. On April 30 the revised participant started on its first turn. At 0.40 seconds the actor detector chose the white cloud at the left of the court. The search stayed at that horizontal position, missed the yellow bird and sent no further flap. The selected notebook stayed on the title screen. The three-gate requirement failed on this course. The contest-practice download remains the shared-reader release. [See the mistaken selection in the two original frames](missed-bird.png) · [Recorded coordinates](opening-readings.json) · [Criteria frozen before the untouched course](https://github.com/lucronn/sdcp/tree/3c38bcae/benchmarks/flapping-gaps/painted-course/documented-start)

The installed experiment passed **970 tests**. On the same 1,192 archived organizer requests from eight games, the selected and experimental endpoints returned identical actions. The sample includes all four public starter games, two memory episodes, a column puzzle and a warehouse puzzle. Each endpoint stayed open through the entire eight-game sequence. [Per-game results and request digests](mixed-results.json) · [Published eight-game camera](https://github.com/lucronn/sdcp/releases/tag/mixed-camera-replay) · [Installed tests](installed-tests.txt)

On Ubuntu 24.04, both experimental packages rebuilt to their Mac notebook hashes. On the April 8 course the selected notebook scored **0** and the revision scored **8**. Both delivered all **149 decisions and 596 pictures**. Ubuntu drew the numeral 1 with a wider foot. The Mac-only score reader missed it and rejected the apparent jump from 0 to 2. I transcribed the native glyphs from the original photographs and used them to check every Ubuntu frame. [Native score and input receipts](ubuntu-results.json) · [See the printed digits](ubuntu-digits.png) · [Ubuntu organizer run](https://github.com/lucronn/sdcp/actions/runs/52020111993) · [Download both original cameras](https://github.com/lucronn/sdcp/releases/download/painted-flight-practice/painted-ubuntu.tar.gz)

The score reader runs outside both players. The [ten pictured reference digits](../counter-examples.png) come from the original game cameras. Six came from the development recording and four were transcribed after the April 19 flight. [Source-frame timestamps and digests](../counter-examples.json) · [Recount these results from the archived pictures](../)

## Earlier flight courses

On nine of the thirteen earlier 30-second courses and on the 90-second flight, the gravity-and-color notebook reproduced every recorded release input. Four courses reached a different steering choice. I played those four all the way through with the shared-start notebook and compared them with the release's original matched games. All eight cameras contained 596 pictures, 149 decisions and a readable score on every picture. [First different decisions](../earlier-results.json) · [All eight score histories](older-live.json) · [Originals for the comparison](https://github.com/lucronn/sdcp/releases/download/painted-flight-practice/older-flight-cameras.tar.gz)

| Earlier course | Selected | Shared start key |
| --- | ---: | ---: |
| February 9 | 4 | 4 |
| March 5 | 4 | 2 |
| April 4 | 4 | 3 |
| April 16 | 4 | 4 |

From this directory, run `python old_archive.py older-flight-cameras.tar.gz ORGANIZER_KIT` to recount the four pairs. For Ubuntu, extract the Mac camera bundle into `MAC_CAMERAS` and run `python ubuntu.py painted-ubuntu.tar.gz MAC_CAMERAS ORGANIZER_KIT`. [Download sizes and SHA-256 values](../downloads.json)
