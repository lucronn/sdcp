# Four positions before a turn

I kept the previous two cockpit positions for one more decision. On the two new recordings, the extra history brought **129 of 197** long forecasts within 15 pixels. The previous tracker managed **109**. I needed a 10% reduction in median error on every recording. J improved by **7.7%**, so I stopped at the replay test. [What I required](protocol.md) · [Issue 330](https://github.com/lucronn/sdcp/issues/330)

| Camera | Changed / readable | Median error in pixels | 90th percentile | Within 15 pixels |
| --- | ---: | ---: | ---: | ---: |
| [D, calibration](d.json) | 27 / 112 | 13.63 → 9.14 | 59.78 → 48.61 | 59 → 72 |
| [G](g.json) | 20 / 99 | 12.35 → 9.69 | 59.50 → 58.36 | 53 → 61 |
| [H](h.json) | 20 / 89 | 18.92 → 11.81 | 61.50 → 58.36 | 43 → 51 |
| [I](i.json) | 20 / 92 | 12.55 → 9.60 | 55.22 → 48.87 | 49 → 59 |
| [J](j.json) | 22 / 105 | 10.24 → 9.45 | 58.36 → 49.92 | 60 → 70 |

Each row follows one original camera. The left numbers come from the [fractional tracker](../README.md). The right ones include the [turn correction](turn.patch). I used the earlier G and H error breakdown to choose what to work on. I froze the code and criteria before I checked the correction against G, H, I or J. Across those four cameras, the change helped 65 of the 82 revised sequences, hurt 14 and tied three at the first position.

Each comparison replays all 424 original commands and checks the forecast 0.58 seconds ahead. The four held positions keep their original horizontal coordinates, steering keys, button states and timing. I used the camera for the original pilot in both fresh [Ubuntu pairs](../archives.json). The new player never sees a future picture. Each linked report includes the individual measurements and exclusion counts.

## Replay

Follow the [parent setup](../README.md#reproduce-the-comparison) through the trial build. In this directory build the second trial from the first. The build runs 1,052 installed tests. The first three recordings use the existing cache. The last two download the original cameras into memory. [Player and source](https://github.com/lucronn/sdcp/releases/tag/flight-cockpit-turn) · [Expected package](package.json) · [Verifier](check_turn.py)

```sh
python -B build.py "$WORK/trial/practice-source.tar.gz" "$WORK/selected/kit" "$WORK/turn"
for run in d g h i j
do
    set -- "$run" "$WORK/selected/kit" "$WORK/selected/source" "$WORK/trial/installed" "$WORK/turn/installed"
    case "$run" in
        d|g|h) set -- "$@" --cache "$WORK/earlier" ;;
    esac
    python -B check_turn.py "$@" > "$WORK/turn/$run.json"
    cmp "$WORK/turn/$run.json" "$run.json"
done
```
