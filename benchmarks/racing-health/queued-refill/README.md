# Turning back after the refill

**I kept the existing release.** The revision scored 3,529 on the ten-minute course. The release scored 3,530. Both avoided crashes and the other three public games matched on all 447 decisions. [Full results and matched pictures](full/)

In Off Line the car scores while it is on the stripe. At 17.80 seconds the released player could see a blue refill above the car. It asked for four more Down ticks. The revised player compared two actual pictures and the next four keys already scheduled by the organizer. Those keys would carry the car into the refill before a new command could move it. The revision asked for four Left ticks to return to the stripe. The car's visible fill rose from 46% to 79% in both games at 17.90 seconds. The two cameras first differed at 18.05 seconds. The revision returned to green at 18.15, the release at 18.35. The 30-second scores were 170 and 168. This was the run on which I developed the rule. [Side-by-side replay](../../../media/practice-demos/racing-queued-refill/already-on-the-route.mp4) · [Both game records](mac-known.json) · [Original controls, photograph and health readings](archived-decision.json)

I froze the notebooks before playing the short comparison. The standard course uses the same fixed road; the new date and seed salt change the run. The two other layouts change the organizer's practice obstacle seed. All twelve runs finished without a crash or missed decision. Each 30-second game made 149 decisions, and each 45-second game made 224. The replay reproduced every original reply. Scores below are each player's best photographed score in one life. [Registered conditions](protocol.md) · [Qualification](qualification.json)

| Host | Course | Points, release → revision | Frames on the green stripe, release → revision |
| --- | --- | --- | --- |
| Mac | Standard, 30 s | 168 → 168 | 561 → 563 |
| Ubuntu | Standard, 30 s | 168 → 168 | 561 → 563 |
| Mac | First held-out course, 45 s | 242 → 245 | 808 → 817 |
| Ubuntu | First held-out course, 45 s | 243 → 244 | 809 → 813 |
| Mac | Second held-out course, 45 s | 243 → 243 | 813 → 813 |
| Ubuntu | Second held-out course, 45 s | 243 → 243 | 813 → 813 |

On each host, the new rule discounted a refill twice on the standard course and once on each held-out course. The car's pictured fill rose at least 15 percentage points within one or two frames in all eight instances. These are four course events reproduced on two hosts. The game photographs and original wire requests are retained for every reading. [Measurement rule](pickup-check.md) · [Mac pictures and readings](mac-pickups.json) · [Ubuntu pictures and readings](ubuntu-pickups.json)

On the four original starter recordings the frozen notebooks differed on one of 149 Off Line decisions and agreed on all 447 requests from the other games. The candidate passed 1,016 installed tests on Mac and native Ubuntu. The short results qualified it for the full stock course and fresh starter checks. [All starter controls](starter-actions.jsonl) · [Native results](https://github.com/lucronn/sdcp/actions/runs/52067191038) · [Full-course conditions](full-course.md) · [Ten-minute race and three other games](https://github.com/lucronn/sdcp/actions/runs/52067766459)

[Notebook, source and original games](https://github.com/lucronn/sdcp/releases/tag/queued-racing-refill) · [Download sizes and SHA-256 digests](archives.json) · [Policy change](planner.patch) · [Rebuild from the released source](build.py)
