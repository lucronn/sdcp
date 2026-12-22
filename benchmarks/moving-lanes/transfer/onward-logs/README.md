# Choosing a log with a way forward

On the July course the first frog crossed two right-moving river lanes. The second frog boarded a different log. In 175 decisions it never had a safe hop ahead. Both rows moved right together. [July pictures and measurements](../open-bays/july-platforms.json)

The revision compares the visible width of the log with a platform in the next lane. When adjacent rows drift together, it favors a log with enough overlap to land. It can also step back to a counter-moving row to try another approach. On the original July pictures it first stepped back at **47.4 seconds**, then made 24 different choices across the recording. On the May winning camera it reproduced **448 of 448** decisions. [July replay](july-replay.json) · [May replay](may-replay.json)

The source patch applies to the [faster five-bay notebook](../open-bays/combined/). The patched source rebuilt the frozen notebook exactly and passed 646 tests. The two added tests cover left- and right-moving logs, missing supports and unequal speeds. [Patch with tests](reader.patch) · [Notebook identities](builds.json)

I registered the 90-second first games on July, May and unseen August before play. July’s target is two bays. May’s is another visible five-bay win. The August comparison keeps both first attempts, including any step backwards. [Registration](https://github.com/lucronn/sdcp/issues/143#issuecomment-7967141508)

## Where the July route closed

Both first games filled **one bay at 33.6 seconds**. The revised player stepped back at 47.4 seconds and tried several other logs. Its second frog reached the same river lane as the earlier frog. The earlier player received 449 of 449 turns and the revision received 447. Neither recorded an action error or a terminal screen. [Both scorecards](july.json) · [Original games and notebooks](https://github.com/lucronn/sdcp/releases/download/moving-lanes-evidence/onward-july.tar.zst) · [Archive checksum](july-archive.json)

At **43.6 seconds**, the frog was 6% of the way across the screen from the left. The last pair of logs that overlapped enough for a forward hop was at the far right, starting at 97%. Across the remaining **231 decisions** in each game, those two rows showed no sufficiently wide overlap anywhere on screen. Both rows were readable on every decision after the first home. [Two annotated original pictures](last-july-overlap.jpg) · [Overlap measurements](july-overlap.json) · [Registered ten-minute comparison](https://github.com/lucronn/sdcp/issues/143#issuecomment-7967336316)

To reproduce the short July comparison, run `python score_pair.py /path/to/extracted-originals july --check july.json`. To measure the platforms on the two games, run `python log_overlap.py /path/to/reader-source /path/to/extracted-originals july.json`.

## May

Both first players filled all five bays. The earlier build won at 86.4 seconds and received all 449 turns. The revision won at 75.0 seconds and missed the turn at 0.4 seconds. On each player's exact recording, the other notebook reproduced every move. These two games show that both versions can win May. [Both scorecards](may.json) · [Cross-replay on both cameras](may-cross-replay.json) · [Earlier original](https://github.com/lucronn/sdcp/releases/download/moving-lanes-evidence/combined-steering-may.tar.zst) · [Revised original](https://github.com/lucronn/sdcp/releases/download/moving-lanes-evidence/onward-may.tar.zst) · [Revised checksum](may-archive.json)

## Unseen August traffic

All four road lanes differed from July before the first possible move. Both notebooks got **three frogs home**, at **13.0, 39.8 and 53.8 seconds**. The fourth reached the last river lane. The earlier player received 448 turns and the revision received all 449. Every shared move matched. The onward-log revision remains an experiment. [August originals](https://github.com/lucronn/sdcp/releases/download/moving-lanes-evidence/onward-august.tar.zst) · [Both scorecards](august.json) · [Opening traffic](august-opening.json) · [Archive checksum](august-archive.json)

On the ten-minute July clock, the five-bay release got one frog home at 33.6 seconds. The camera showed Game Over at **112.05 seconds**. The first 90 seconds matched its earlier attempt on all 449 decisions and all 1,796 frames. The last sufficiently wide connection between the two middle log rows was at 43.6 seconds. None appeared on the following 342 readable decisions. All 2,999 scheduled turns arrived. [Original Game Over picture](first-full-july-finish.jpg) · [Ten-minute scorecard](first-full-july.json)

The July film follows both original games at the same game times. At 90 seconds each player had filled one bay. The earlier player lost at 1:52. The revised player boarded a log that lined up with the next lane and reached two more bays at **2:53 and 3:49**. Its game ended at 4:09. [Watch the 12-second comparison](the-next-log.mp4#t=0.1) · [Render the five excerpts from the original frames](july_film.py)

## Ten minutes on the July river

The five-bay release filled **1 of 5 bays** and answered 2,999 of 2,999 decisions. The camera showed Game Over at 112.05 seconds. No further sufficiently wide overlap was visible on the measured decision pictures after 43.6 seconds. In the common 90-second prefix, 449 of 449 shared moves and 1,796 of 1,796 shared pictures matched its own short run.

The alternative log-choice player filled **3 of 5 bays** and answered 2,997 of 2,999 decisions. The camera showed Game Over at 249 seconds. The next sufficiently wide overlap between the two middle log rows appeared at 162.4 seconds. The frog was first on a connected log at 165.4 seconds after the earlier window. In the common 90-second prefix, 447 of 447 shared moves and 1,788 of 1,788 shared pictures matched its own short run. [Both full scorecards](full-july.json) · [Original games and notebooks](https://github.com/lucronn/sdcp/releases/download/moving-lanes-evidence/full-onward-july.tar.zst)
