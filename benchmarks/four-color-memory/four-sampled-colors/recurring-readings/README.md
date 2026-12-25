# Remembering the colors of a returning flash

When a pad goes dark and lights up again, the camera can send exactly the same JPEG it sent two pictures ago. The previous notebook took a new measurement each time. The revision keeps the four measured colors for up to eight recent pictures. It reuses them only when the bytes and the four measurement positions still match. It checks the clock, clicks, echoes and board movement on every frame. Oversized pictures bypass retention. Failed native reads fall back to the full thumbnail. The extra JPEG storage is bounded at 512 KiB per reader. [Actual source change](recurring.patch) · [Geometry, eviction and fallback tests](test_recurring_readings.py)

[Watch eight seconds from level 49 at original speed](https://lucronn.github.io/sdcp/#replay-fda97468322cc003). Both notebooks see the same board. The counters show how many times each called the native JPEG reader for the rows crossing the four pads. The latest measurement appears in four color swatches. A repeated picture still arrives at the player in full.

| Original camera replayed on Mac | Previous row reads | Revised row reads | Previous whole-player CPU | Revised whole-player CPU |
| --- | ---: | ---: | ---: | ---: |
| Ten minutes on Hard | 2,950 | 504 | 1,051 ms | 269 ms |
| Thirty seconds on Easy, with an early repeated picture | 286 | 122 | 113 ms | 62 ms |

Both notebooks made all 2,999 moves from the Hard recording and all 149 from Easy. Each reported the same colors, sample positions, phases and camera ticks on all 11,995 Hard and 595 Easy readings. I timed seven fresh processes per notebook and camera, alternating order. The CPU numbers are medians of total time inside the player. Each observation received newly copied JPEG buffers. [Hard measurements](mac-hard.json) · [Easy measurements](mac-easy.json) · [Original Linux Hard and Mac Easy cameras](https://github.com/lucronn/sdcp/releases/tag/first-fading-control) · [Preregistered thresholds](registration.md)

## Reproduce

Extract the preceding [first-fading-control](https://github.com/lucronn/sdcp/releases/tag/first-fading-control) source archive into `BEFORE` and prepare the original organizer kit. Build the previous notebook's native helper cell in `BEFORE`. Extract `hard-full-after.tar.gz` for the Hard camera and the `delayed-easy-after` directory from `mac-fresh.tar.gz` for the Easy camera. Then run the following from this directory.

```sh
python build.py practice-source.tar.gz KIT NEW
python ../replay.py --compare BEFORE NEW/installed KIT HARD_CAMERA --builds builds.json --output hard.json
python ../replay.py --compare BEFORE NEW/installed KIT EASY_CAMERA --builds builds.json --output easy.json
```

[Download the frozen revision](https://github.com/lucronn/sdcp/releases/tag/recurring-color-readings) · [Follow the native comparisons](https://github.com/lucronn/sdcp/issues/227)
