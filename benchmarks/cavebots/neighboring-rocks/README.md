# The dig between two decisions

Across two Cavebots games, the player requested 46 digs. The practice recorder could verify 11 of them. Looking at the picture delivered 50 milliseconds before each decision raised that count to **39** in the very same games. [Watch one dig in 14 seconds](between-two-decisions.mp4) · [Test and outcome](https://github.com/lucronn/sdcp/issues/73)

| Two minutes on the Mac | Dig requests | Verified from decision pictures | Verified with the intervening picture | Still unresolved |
| --- | ---: | ---: | ---: | ---: |
| September 6 | 23 | 5 | 19 | 4 |
| May 14 | 23 | 6 | 20 | 3 |

At 3.40 seconds on September’s board, the player clicked a green rock with zero stone in inventory. At 3.75 seconds the rock had cleared and the counter showed one stone. Both were still visible at 3.80, when the player issued its next order. The old recorder had only one confirming decision picture before that order ended attribution. [September crops and receipts](september/history.json) · [May crops and receipts](may/history.json)

The recorder still requires a delivered click, a changed tile and a higher stone balance in both pictures. The two pictures must be on consecutive rendered frames after the click was applied. If the intervening frame is unusable, the recorder can still count a later pair of decision pictures. The participant receives its usual observations and chooses its own controls. [Recorder changes](recorder.patch) · [Checks for stale pictures, failed clicks and unchanged rock or stone](test_cave_dig_history.py)

## The live repeat

I ran September again with the new recorder. All 599 decision pictures and controls matched the original run. The recorder confirmed 19 digs live. Each of the five it had previously verified was reported one decision, or **0.2 seconds**, sooner. I selected the recorder for Mac practice and rebuilt the installed contestant byte for byte. All 440 tests passed. [Confirmation frames](results.json) · [Mac installation receipt](selection.json) · [Test results](active-tests.txt)

## Could the player have skipped an unreachable rock?

I also checked the four neighboring tiles at every dig request. None of the 46 targets had four positively identified rock neighbors. The two-decision warning check found no confirmed refusal in these games. I kept the existing targeting rule. The dates returned the same organizer seed, but **11 visible tiles showed different materials** before the first dig. The opening pictures and individual tile readings are in the scorecard. [September requests](september/survey.json) · [May requests](may/survey.json) · [Board comparison](results.json)

The first recording attempt stopped before a single decision. Its recorder expected the fields of an anonymous external game. The organizer includes public game information in Cavebots. I added a published-game option, preserved the failed receipt, and restarted from the beginning. [Original error receipt](recorder-startup-error.json)

## Reproduce

Download the [practice source, both full game archives and the live repeat](https://github.com/lucronn/sdcp/releases/tag/cave-dig-history). The [Mac contestant](https://github.com/lucronn/sdcp/releases/tag/card-picture-reuse) is the same notebook used in all three games. Use the organizer competition ZIP and its practice environment for new games. The public source archive includes the notebook builder, recorder and tests.

Extract the source into a directory called `runner`, and each game into its own directory. The repeat stores only pictures that differ from the original September archive. To reconstruct it, extract `september.tar.gz` into an empty repeat directory first, then extract `september-repeat.tar.gz` there. From this benchmark directory:

```sh
python /path/to/runner/build_submission.py /tmp/sdcp-contest.ipynb
python play_cave.py /path/to/runner /path/to/generalist-gaming-agent.zip /tmp/sdcp-contest.ipynb /tmp/new-game 2026-09-06
python survey.py /path/to/september
python dig_history.py /path/to/september /path/to/runner
python dig_history.py /path/to/september-repeat /path/to/runner --updated
python movie.py /path/to/september /tmp/dig.mp4
python results.py --check
```

The last check uses the lossless crops included here. It verifies the control receipt, original picture identity, tile colors and stone digits for every new claim on both boards and the live repeat. The full archives also cover every unresolved request. [Notebook and source identities](identity.json) · [Raw timings, original pictures and input receipts](https://github.com/lucronn/sdcp/releases/tag/cave-dig-history)
