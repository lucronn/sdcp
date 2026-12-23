# Reusing the racing driver's search coordinates

The released racing driver looks 26 ticks ahead. When it sees a different obstacle, its possible car positions often stay the same. Across eight earlier roads the vertical search geometry repeated on 4,154 of 4,744 route calls with a 128-entry cache. This trial stores bounded tables of reachable columns, stripe distances, shifted rows and their order. Every decision still reads current obstacle and health pickups from the camera and runs the normal route search. [Participant changes](planner.patch) · [Geometry and changed-obstacle tests](test_race_geometry.py)

## Measured results

On a new two-minute road, **599 steering replies** and **2,396 camera frames** matched. Median CPU per decision went from **3.30 to 3.18 ms**. The median round trip through the practice gateway went from **7.43 to 7.25 ms**. Both cars crashed at 30.70 and 61.30 seconds. The game printed **174 points** after each crash and showed **332** at the finish. The organizer supplied no raw score and saved zero. [Original scorecards](scorecards.png)

[Watch both notebooks drive the new road](geometry.mp4) · [Original Ubuntu timing passes](ubuntu-cpu.json) · [Mac timing passes](mac-cpu.json) · [Complete timing and camera checks](results.json)

| Road | Released | Trial | Decision CPU |
| --- | ---: | ---: | ---: |
| 1 | 1,469.3 ms | 1,426.2 ms | 2.9% less |
| 3 | 1,485.9 ms | 1,431.2 ms | 3.7% less |
| 5 | 1,514.6 ms | 1,442.3 ms | 4.8% less |
| 7 | 1,476.4 ms | 1,397.5 ms | 5.3% less |

The table covers all 599 decisions per road. Across the separate planner-only runs on eight roads, the route search used 2,044 ms in the release and 1,687 ms in the trial. The vertical positions repeated on 4,133 of 4,716 planner calls.

The trial used **4.2% less decision CPU on Ubuntu** and **3.3% less on the Mac** across the four roads. It was quicker on every Ubuntu road. I kept the current contest notebook because the overall Ubuntu gain fell short of the 5% release target.

The candidate matched all **4,792** archived replies as well as **26,654** recorded controls on the 46-road release corpus. Its rebuilt package passed 751 tests and loaded all six native helpers. [Release corpus](history.json) · [Candidate and compressed camera originals](https://github.com/lucronn/sdcp/releases/tag/racing-route-geometry) · [Native run](https://github.com/lucronn/sdcp/actions/runs/51382436078)

I canceled the first run before play because staging had discarded the source archive after verifying and unpacking it. I corrected the runner to retain those bytes. Both notebooks rebuilt with their registered identities. [Initial run](https://github.com/lucronn/sdcp/actions/runs/51382316135) · [Runner correction](https://github.com/lucronn/sdcp/commit/27760ce13cf5a7c9fc21e1cfcc1c38cd2fc1a3f2)

## Registered comparison

Replay all eight new courses from the previous height trial and match every one of the current notebook's replies. On courses 1, 3, 5 and 7, measure complete participant CPU on one logical Ubuntu CPU. Start each episode with a fresh driver and empty trial geometry caches. Warm each worker once, then alternate which notebook goes first for eight paired passes on each road. Keep archive restoration, timing instrumentation of the planner and response checks outside the participant timer. Measure route-only time and actual cache hits separately. Require at least a 5% reduction in the sum of the four median episode CPU times and a gain on at least three courses. [Course selection and gates](course.json) · [Archived cameras](../keep-height-on-costly-turns/archives.json)

Run the two notebooks on previously unopened road **913713** for two minutes each on Ubuntu. Require all 599 decisions, all 2,396 identical camera frames, matching visible scores, a lower median participant CPU time and a median gateway time within 5% of the current notebook. Preserve one paired repeat if a clock is short. A candidate passing these checks must also reproduce the broader release corpus and save layouts before selection. [Notebook identities](builds.json) · [Rebuildable package](package.json) · [746 other-game replies](other-games.json)
