# Trading one food for more charge on floor eight

On floor eight, the new route took **8.8 seconds** instead of **18.4** and saved nine charge. By floor fifteen that advantage was gone. Both players reached floor sixteen with two charge left. The trial had 20 food and scored **320**. The installed player had 22 and scored **352**. Both answered all 2,999 turns in ten minutes. I kept the installed player. [Watch the comparison](retry-routes.mp4) · [First run and scorecard](april.json) · [Protocol published before the game](https://github.com/lucronn/sdcp/issues/33#issuecomment-7897043064)

| April 17 practice on Mac | Installed player | Trial |
| --- | ---: | ---: |
| Moves delivered | 2,999 | 2,999 |
| Opening charge on floor 8 | 37 | 37 |
| New food in the room | 2 | 1 |
| Charge on entering floor 9 | 29 | 38 |
| Seconds to the next floor | 18.4 | 8.8 |
| Highest score seen in ten minutes | 352 | 320 |
| Floor at that score | 16 | 16 |

On the fifth attempt the opening picture matched on all 600 cells. Both players had already tried two routes on earlier visits. The trial can take a route that gained one fewer food if it gained at least a battery’s worth of charge relative to the other, and the costlier route would leave too little for a later floor. The rule requires completed visits with similar starting charge. The two players agreed for the first 2,545 pictures and controls. At 8:29.2 the installed player went right. The trial went up. The replay draws their recorded positions on that opening picture and ends with the original best-score images.

The lead in charge narrowed from nine on floor 11 to two on floor 12. Both entered floor 15 with 14 charge. The scorecard contains the entry frame, game time, charge and food on every subsequent floor in the same attempt. The full April result ended the trial before live June or installation checks.

Both hosts built the same trial notebook and passed **410 source tests** each. On the archived June board, both notebooks reproduced all 2,999 inputs. Those were recorded observations. The April comparison above used fresh game responses and a previous full control run on the same organizer layout. Scores come from the visible game counter in local practice. The organizer withheld a raw score. [Original control](../) · [Trial run archive](2026-04-17-candidate.tar.xz) · [Frozen notebook](candidate.ipynb) · [Replayed inputs](optical-replays.json) · [Mac tests](mac-suite.txt) · [Linux tests](linux-suite.txt)

## Reproduce

Run from this directory with Python, Pillow, NumPy and Polars installed. The audit rebuilds the frozen notebooks, runs the targeted regression tests and binds both archived input sequences to their original controls. The score comparator rechecks the dated layout, original pictures, actions, counters and restarts in both games.

```sh
python audit.py
python compare.py april --check
python build.py candidate /tmp/april-retry.ipynb
cmp candidate.ipynb /tmp/april-retry.ipynb
```

With the public organizer Python kit and native compiler available, `python prefix.py /path/to/organizer candidate` repeats the optical comparisons. FFmpeg and Pillow can rebuild the film with `python movie.py retry-routes.mp4`. [Contest](https://www.kaggle.com/competitions/generalist-gaming-agent)
