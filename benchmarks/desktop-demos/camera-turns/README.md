# Measuring a camera turn from the screen

I asked SDCP to turn until a piece of scenery had moved 12 pixels. A separate recorder measured 12.5 pixels in the finished picture. The slow replay shows the same turn as the original monitor recording. [Slow replay](native-turn-slow.mp4) · [Original native monitor](native-monitor.mp4) · [Browser monitor](browser-monitor.mp4)

On December 7, 2026, I compared two versions on the same three browser turns and three native turns. Both finished five of six. The revision checked three narrow rows of texture for movement before taking a wider reading to confirm where the scene had settled. On fresh assignments it finished three of three browser turns and one of three native turns.

| Across the six matched turns | Earlier reader | Revised reader |
| --- | ---: | ---: |
| Pixels requested | 861,348 | 521,606 |
| Times it requested pixels | 88 | 85 |
| Mouse movements sent | 18 | 18 |
| Total time | 5.465 s | 4.885 s |

I also tested a browser that deliberately waited 140, 210 or 340 milliseconds to redraw. Both readers finished all three turns. The revision requested fewer pixels but checked more often. It took 3.589 seconds in total against 3.534 seconds for the earlier version. [Every turn and its independent measurement](measurements.json)

Two desktop recordings survived alongside the camera study. In one, the agent followed a route from a text register into a rate sheet and read **Silver** after eleven scroll inputs. In the other, the dispatch pass changed after staging. The agent reread it and withheld the handoff. [Document lookup](document-lookup.mp4) · [Revised dispatch pass](revised-dispatch.mp4) · [Original recording checksums](../archive-recordings.json)
