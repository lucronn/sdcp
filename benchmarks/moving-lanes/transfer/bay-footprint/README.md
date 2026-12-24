# The frog missed by two pixels

Both players saw the same first **512 pictures** on June’s course. At **25.60 seconds** the earlier player jumped. Its center reached the open bay, but its left side extended two pixels past the wall. The next pictures showed the frog back at the start. The revision let the log carry it another **0.20 seconds**, then jumped into the same bay with **seven pixels to spare**. The first frog stayed there at 26.20 seconds. The revised notebook won at **78.8 seconds**, the earlier one at **84.2**. [Watch the two jumps](../../../../media/practice-demos/bay-footprint/two-pixels.mp4) · [Both measured silhouettes](june-jumps.json) · [Prediction before the jump](june-forecast.json)

The existing player estimated log speed from two pictures and measured how long a hop took from previous hops. Its last move checked the frog’s center against an open doorway. The new check measures both sides of the frog in the current picture. It projects that width through the observed timing uncertainty. If the jump is too close to the wall and another decision on the same log would bring both edges inside, the player waits and reads the next picture. The projection uses half-resolution participant coordinates. The two- and seven-pixel margins above come from independent measurements on the original 920 × 760 JPEGs. [Player change](player.patch) · [Measure original landing pixels](landings.py)

| 90-second course | Earlier notebook | With the width check |
| --- | --- | --- |
| March, known loss | 1 frog, lost at 44.4 s | **5 frogs, won at 70.4 s** |
| April, unopened | 3 frogs | 3 frogs |
| June, unopened | 5 frogs, won at 84.2 s | 5 frogs, won at 78.8 s |
| August, unopened | 4 frogs | 4 frogs |

On March the earlier frog overhung three openings by two pixels each. On the new June course the revision still missed a later jump at **57.4 s**. The log was already carrying it past the right side of that bay. Waiting would have taken it farther away. The current check can delay a jump when the opening is approaching. [All four original March attempts](known-march.json) · [June’s remaining miss](june-miss.json)

The fresh courses tied on the number home at 90 seconds. The registered transfer rule required at least one additional frog. Both April runs also missed the 0.40-second decision. All 1,792 available April pictures and 448 replies matched. The selected contest release retains its earlier player. [Registration](registration.md) · [All clocks, gaps and pictured scores](results.json) · [April repeat plan](april-repeat.md)

The [hosted March](https://github.com/lucronn/sdcp/actions/runs/51595225759), [April](https://github.com/lucronn/sdcp/actions/runs/51595229880), [June](https://github.com/lucronn/sdcp/actions/runs/51595234274) and [August](https://github.com/lucronn/sdcp/actions/runs/51595238827) jobs ran each notebook in its own Ubuntu game. Download the experimental notebook and the compact cameras, then restore the original JPEGs with the archive command. The two notebook hashes are in the registration. [Original cameras and notebook](https://github.com/lucronn/sdcp/releases/tag/measured-bay-width) · [Restore command](../../../unfamiliar-paddle/camera-storage/) · [797 installed tests](installed-suite.txt)

The trial also drove the organizer’s four published games for 30 seconds each on Mac. A second notebook server running the selected release received the same live requests. Both returned all **596 controls** identically, with 149 decisions and 600 drawn frames in each game. The SDK’s 102 pinned files matched the public organizer. [Four-game comparison](stock.json) · [Original organizer and reply ledgers](https://github.com/lucronn/sdcp/releases/download/measured-bay-width/four-stock-games.tar.gz)

I repeated April on two fresh workers. Both players again received 448 decisions, missed frame 8 and reached the same three bays. Every available control and all 1,792 original pictures matched each notebook’s first run. The four first replies took between 132 and 153 ms and their organizer receipts show frame 8 had already run. [April repeat measurements](april-repeat.json) · [Independent workers](https://github.com/lucronn/sdcp/actions/runs/51595966458) · [All ten camera archive hashes](https://github.com/lucronn/sdcp/releases/download/measured-bay-width/camera-archives.json)
