# Seeing the crossing in time

When I treated the red ships as moving objects, I got advance warning of **four of 22 losses** across four recorded flights. With the same ships held still in the forecast I got **one**. I needed at least six to try the new steering in a game. I stopped at the recordings. [Thresholds](protocol.md) · [Issue 331](https://github.com/lucronn/sdcp/issues/331)

![The original pictures from course I. Two pictures of the crossing followed by the explosion and the count dropping from eight ships to seven.](crossing.png)

The pictures above show the [earlier aiming trial](i-trial.json) I used to investigate the first loss. My ship is green. The red ship is moving down and left. Each strip of spare ships comes from the top of that same game picture. I measured center-to-center distance on the 200-pixel steering image. The figure converts the estimate to the 1,600-pixel game view. The gap forecast dropped from 61 pixels to 23. The game showed one fewer ship at 13.8 seconds. [Rebuild the figure](picture.py)

## Four checks on the original pilot

| Course | Eligible turns | Nearby track | Losses | Moving alerts | Losses flagged | Stationary alerts | Losses flagged |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| [G](g-selected.json) | 325 | 108 | 5 | 6 | 1 | 2 | 0 |
| [H](h-selected.json) | 288 | 83 | 8 | 2 | 1 | 0 | 0 |
| [I](i-selected.json) | 333 | 136 | 6 | 9 | 1 | 6 | 1 |
| [J](j-selected.json) | 369 | 130 | 3 | 5 | 1 | 1 | 0 |
| Total | **1,315** | **457** | **22** | **22** | **4** | **9** | **1** |

The moving forecast flagged 1.67% of eligible turns. Five alerts came 0.4 or 0.6 seconds before a drop in reserves. Two of those warned about the same loss on G. The other 17 alerts had no loss in that window. These counts include every confirmed loss, even when SDCP lost sight of its own ship. A warning alone cannot show whether turning would have saved it.

The original player repeated all 1,696 commands from the four flights. I used the same verified game pictures, held keys and measured ship motion for both forecasts. I varied only whether red ships kept moving in the prediction. The detector looks for red wings or a connected red silhouette. Other threats and targets that disappear can go undetected. The earlier D and I trial recordings used for diagnosis are outside this table. [Movement estimate](route.py) · [Replay and matching](measure.py) · [D](d-selected.json)

## Reproduce

Follow the [flight setup](../tracking/README.md#reproduce-the-comparison) through the trial build. Use its working directory, create the earlier camera cache and run these commands here. The camera loader checks the archives before playback. The last command rebuilds the figure from the released course I pictures.

```sh
mkdir -p "$WORK/earlier"
for camera in d-selected i-trial g-selected h-selected i-selected j-selected
do
    source_folder="$WORK/selected/source"
    if [ "$camera" = i-trial ]
    then
        source_folder="$WORK/trial/installed"
    fi
    python -B measure.py "$camera" "$WORK/selected/kit" "$source_folder" "$WORK/earlier" > "$WORK/$camera.json"
    cmp "$WORK/$camera.json" "$camera.json"
done
python -B picture.py
```
