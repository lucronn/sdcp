# One more step for a flower

I let the maze player try one flower it had seen on two earlier visits. The first arrow missed. A later arrow caught the flower **1.6 seconds** after the first move. The agent reached floor twelve with **36 charge instead of 31** and one extra nutrient. Getting there took an extra **2.4 game seconds**. [Four original pictures](april-harvest.png) · [Both crossings and controls](april-move.json)

![The first right arrow missed the flower. A later arrow collected it and charge rose from 30 to 40.](april-harvest.png)

The first 2,189 April actions and their pictures matched the parent. At 438 seconds, the ordinary up arrow could leave 31 charge at the stairs. The experiment tried right because a miss could still leave 29, the cost of one step away and back. The flower moved down. Two down arrows later, the player pressed right toward the adjacent flower. It stayed on its square, nutrients rose from 16 to 17, and charge rose from 30 to 40. The trial reached its 320-point peak 0.8 seconds earlier than the parent. [Independent picture and receipt checker](april_move.py) · [April ledger](april/run.json.gz)

| Ten-minute organizer practice | Selected peak | Parent peak | Trial peak | Decisions delivered | Action errors |
| --- | ---: | ---: | ---: | ---: | ---: |
| April 17 | 352 | 320 | 320 | 2,999 / 2,999 | 0 |
| September 16 | 1,504 | 1,504 | 1,504 | 2,997 / 2,999 | 0 |

In September the player tried one interception. It reached the target square and the flower moved away. The player had already reached 1,504 points. April fell short of the release threshold of 353. I kept the selected notebook on Mac and Linux. The scores here are the peaks printed in the game. The organizer’s local gateway wrote 0.0 for its empty raw score. [Both games and all attempts](results.json) · [Installed notebooks](registries.json) · [Criteria fixed before play](https://github.com/lucronn/sdcp/issues/33#issuecomment-7859650868)

The practice recorder saved the visual readings used at every decision, including the depletion and title screens. Mac and Linux independently reproduced every returned action from each practice. The two ten-minute games ran on Mac. [Mac routing replay](mac-replay.json) · [Linux routing replay](linux-replay.json) · [Original participant change](reserve-step.patch)

Run `python results.py` and `python april_move.py` here with Pillow and Polars. To replay the frozen navigator, rebuild the trial from its parent with `python build.py parent.ipynb trial.ipynb`. Extract its runtime using the notebook digest in `identity.json`, then run `python replay_live.py runtime april` or `python replay_live.py runtime september` with the organizer’s practice package available. [Runtime extractor](../maze-exact-reuse/selected-notebook/extract_runtime.py)
