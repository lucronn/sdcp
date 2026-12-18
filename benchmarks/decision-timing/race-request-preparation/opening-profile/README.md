# Replaying the maze turn that used 144 ms

I restarted the selected maze navigator in a fresh Python process and gave it the same five pictures in order. It also received the recorded frame number, game time, previous action and decision interval. Reading an unavailable field fails the replay. In five runs on each host it returned all five original moves, ending with `skip`. [Original Linux pictures](../maze-opening.tar.gz) · [Recorded fields](recorded-fields.json) · [Navigator replay](replay_maze_opening.py)

| Fifth picture | Mac | Linux VM |
|---|---:|---:|
| Median navigator CPU | 6.81 ms | 16.85 ms |
| Median CPU inside scene reading | 6.80 ms | 16.82 ms |
| Median CPU in the rest of the navigator | 0.01 ms | 0.03 ms |
| Five navigator runs, minimum to maximum | 6.69–7.13 ms | 15.86–18.30 ms |

The Linux practice run spent 144.0 ms of CPU in the whole participant on that picture. The earlier live comparison took 42.9 ms. The isolated navigator replay reached neither duration. An in-game clock around scene reading and the rest of the participant would distinguish those paths on the next slow turn. [Live receipts](../linux-circuit.json.gz) · [Prior live run](../../../cave-counter-reuse/linux/circuit.json.gz)

In a separate reader-only replay, normalizing the board was the largest measured stage. On Linux it used a median 13.49 ms, followed by JPEG decoding at 4.69 ms. The instrumented reader and the uninstrumented control returned the same cells and HUD values on all five pictures on both hosts. [Reader measurements](profile_opening.py) · [Raw CPU samples](timings.json.gz) · [Calculated medians](results.json)

Use `python3 check.py` here to reconcile the recorded outputs. To rerun the navigator, use the Python environment for the notebook, the unpacked notebook directory containing the selected agent and native helpers, and the organizer dataset.

```sh
python replay_maze_opening.py /path/to/unpacked-notebook /path/to/competition-data \
  ../maze-opening.tar.gz ../linux-circuit.json.gz recorded-fields.json /tmp/maze-navigator.json
```
