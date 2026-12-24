# How much is one wait worth on a moving log?

The released Frogger player priced a wait and a hop at 400 ms. The organizer accepts a new decision after 200 ms of waiting. The revision measures moving logs from consecutive camera pictures and compares routes to a visibly open bay on that clock. A hop still occupies two decisions. After each new picture it checks the route again. [Player change](player.patch) · [Selection rule registered before the games](registration.md)

## Three frogs and Game Over, five frogs and You Win!

In two separate ten-minute Ubuntu games the players received identical camera pictures through **247.6 s**. Both had three frogs home. On the same log the release jumped left. The revision waited, jumped right **0.20 s** later and reached the rightmost bay at **248.6 s**. The release ended at **249.0 s** with three frogs home. The revision filled the remaining bay and won at **409.8 s**. Both games reached 600 seconds and delivered all 2,999 scheduled decisions. [Watch the decision and both endings](../../../../media/practice-demos/river-decision-clock/wait-on-the-log.mp4) · [All original camera comparisons](results.json) · [Hosted runs](https://github.com/lucronn/sdcp/actions/runs/51584122996)

All 4,952 pictures up to and including the first different input matched byte-for-byte across workers. The next four pictures still matched. The two cameras diverged at frame 4,957. On that original Linux picture the revised planner projected a finish inside the rightmost open bay in five decisions, or 1.0 s. The camera confirmed a fourth frog in that bay exactly 1.0 s later. The player used public game pictures and organizer input receipts.

The Mac banner template did not recognize the Linux font. The first scoring pass reported “other lettering”. Reading the first two matching Linux frames and the last two with English OCR confirmed both endings. A separate silhouette tracker followed the final frog continuously for **3,121 frames** from the starting bank into the last bay. [Released ending](release-ending.jpg) · [Trial ending](trial-ending.jpg) · [Banner readings](linux-endings.json) · [Continuous path](linux-winning-route.json)

## Three short independent games per player

| Mac course | Released frogs home | Trial frogs home | Last verified arrival |
| --- | ---: | ---: | ---: |
| July | 1 | 1 | 33.6 s |
| May | 5 | 5 | 86.4 s, winning banner |
| November, unopened course | 2 | 2 | 83.4 s |

Both notebooks made the same 1,347 decisions and received the same 5,388 intermediate pictures across the three courses. All 2,694 scheduled replies across the six games arrived. The next-turn organizer receipt confirmed every reply through the penultimate one in each run. Frog counts come from the game camera. This independent fixture has no numeric organizer score reader.

Replaying the three released cameras four times in alternating order used a median 6.00 s of decision CPU for the release and 6.15 s for the trial. Individual panels varied from 4.44 to 7.37 s. The planner gave no measured CPU saving. [All replay times](mac-cpu.json) · [Timing runner](cpu.py) · [794 installed tests](installed-suite.txt)

## The July decision that prompted the longer run

At 247.6 s on the earlier July Mac recording the release pressed Left. The trial would wait. Its earliest projected route took five 200 ms slots. The observed contact delay was 275 ms and the model included 25 ms of timing uncertainty. Both waiting and moving right began an equally early projected route. This statement concerns the planner's forecast on that one camera image. Only the independent live games measure what happens after either action. [Original replay difference](archive-july-replay.json) · [Instrumented normal participant entry](decision.py)

The selected contest notebook remains the released player. The trial needed to bring an extra frog home on at least one of the three registered short courses to qualify. [Full paired camera results and clocks](results.json) · [Notebooks and original practice recordings](https://github.com/lucronn/sdcp/releases/tag/river-decision-clock)
