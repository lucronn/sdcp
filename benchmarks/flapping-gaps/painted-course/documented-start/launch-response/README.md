# Which one moved when I pressed Space?

On the April 30 practice course, the previous notebook pressed Space to start, picked a white cloud as the bird and skipped its remaining 148 decisions. The revised player checks three pictures around that first flap. It looks for a compact patch of the same color that goes up twice at nearly the same horizontal position. By **0.60 seconds** it had found the bird. Both notebooks received identical pictures through **1.20 seconds**, when the revision queued another flap. The printed score went from **0 to 10 gates in one life**. Both games delivered 149 decisions and 596 camera frames. [Watch both runs](../../../../../media/practice-demos/painted-flight/which-one-moved.mp4) · [Opening positions on the original camera](opening.json) · [Every photographed score change and the first different input](repair.json)

The tracker uses the color it measures in that run. A missing receipt, an interrupted camera or two matching shapes cannot confirm the first flap. Color recovery later in flight is restricted to falls fast enough to change the existing controller's timing. The former experiment's color recovery had changed four older flights. On the frozen download, the revised notebook reproduced every recorded choice on all thirteen earlier 30-second courses and the 90-second flight, **2,386 of 2,386**. It also returned the same **1,192 of 1,192** actions as the selected notebook when their endpoints stayed open for eight other games, including four public starters. [Endpoint comparisons](regressions.json) · [Implementation](flap_flight.py) · [972 installed tests](installed-tests.txt)

| Mac practice course | Previous player | Checks the first flap |
| --- | ---: | ---: |
| April 8 | 4 | 4 |
| April 19 | 10 | 10 |
| April 30, known cloud failure | 0 | 10 |
| May 9, unopened | 0 | 3 |
| May 21, unopened | 6 | 1 |

All ten games delivered 149 decisions and 596 pictures. The May 9 participants saw the same pictures until the revised notebook queued a flap at 4.80 seconds. On May 21 both opening keys succeeded. The revision climbed too late for the second pipe and hit its lower rim. The chosen download remains the shared-reader notebook. [Complete paired results](results.json) · [Frozen course criteria](protocol.md)

On a separate Ubuntu 24.04 organizer the April 30 score went from **0 to 7**. The first different input again came at 1.20 seconds on identical pictures. Both Ubuntu endpoints delivered all 149 turns, and the score was recounted from their original cameras. [Linux scores](linux-results.json) · [Ubuntu job](https://github.com/lucronn/sdcp/actions/runs/52023076474) · [Both Linux cameras](https://github.com/lucronn/sdcp/releases/download/verified-flap-response/launch-ubuntu.tar.gz)

The dates are organizer seed inputs. The score reader runs outside the participant. [Notebook, practice source and original cameras](https://github.com/lucronn/sdcp/releases/tag/verified-flap-response)
