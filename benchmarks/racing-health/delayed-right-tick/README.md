# One right press, 50 ms later

## What happened on road 629503

The released driver scored **661** with either timing. The wider driver scored **360** with either timing and crashed at **57.10 seconds** both times.

At 2.80 seconds both drivers were looking at the same picture. One scheduled a right press at 3.00 seconds. The other scheduled it at 3.05. Every later move was each driver’s own choice. Once both had the same opening press, their next disagreement came at **17.40 seconds**. They saw identical pixels. The release finished the move by steering up. The trial continued right for one more tick. [Actual inputs on the shared picture](later-turn.json)

| Driver | Steering press | Best pictured score | Crashes | Decisions |
| --- | --- | ---: | ---: | ---: |
| Released | Right at 3.00 s | 661 | 0 | 599 |
| Released | Right at 3.05 s | 661 | 0 | 599 |
| Wider | Right at 3.05 s | 360 | 1 | 599 |
| Wider | Right at 3.00 s | 360 | 1 | 599 |

On the first attempt, one game in each pair returned 598 of 599 scheduled decisions. Both pairs were run once more under the registered rule. The table gives the repeat outcomes. All eight original runs are retained.

[Watch the 20-second replay](right-press.mp4) · [Every control comparison](results.json) · [Download the original race pairs](https://github.com/lucronn/sdcp/releases/tag/racing-delayed-right-records)

## Registered comparison

On road 629503 the drivers first disagreed at 2.80 seconds. The released racer scheduled one tick of right steering at 3.00 seconds. The wider driver scheduled the same press at 3.05. They finished with 661 and 360 points respectively. Exchange only that first differing reply. Each driver then chooses all later moves from its own camera.

Run the released and wider notebooks unchanged, then give each the other driver's registered reply. Check the exact picture at the intervention, the applied keys and every earlier camera frame. Each two-minute run needs 599 controls and 2,396 delivered frames. Keep the original recordings and repeat a pair once if either game missed its clock. Compare both first lives, crashes and best visible scores. [Observed choices](choices.json) · [Original driver comparison](../keep-turn-direction)
