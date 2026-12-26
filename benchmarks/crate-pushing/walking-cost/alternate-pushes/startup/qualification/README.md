# Three control schemes on one contest player

The organizer served the same opening picture, instructions and four-crate board three times in a row to each notebook. I changed which physical arrows move the character between games. Each notebook stayed in one process for its three games. Its only evidence about the mapping came from the visible result of a press. The release combines two earlier changes. It counts walking between crate pushes when choosing a route and prepares the rule reader before the game clock starts. [Test registered before play](registration.md) · [Route comparison](../../) · [Startup timing](../)

| Controls in organizer order | Earlier presses | New presses | Earlier finish | New finish |
| --- | ---: | ---: | ---: | ---: |
| Standard arrows | 24 | 23 | 5.0 s | 4.8 s |
| Both axes reversed | 28 | 27 | 5.8 s | 5.6 s |
| Left and right reversed | 26 | 25 | 5.4 s | 5.2 s |
| **Total** | **78** | **75** | **16.2 s** | **15.6 s** |

Both players answered all 74 scheduled turns in each game. When both axes reversed, the new player's first Up press left the character in place. Its Down press moved the character up, visible at frame 16. Each win has a final push, an accepted input and a confirming picture. The organizer saved 0.0 for these practice fixtures. Finish time comes from its frame clock. [12-second replay](https://lucronn.github.io/sdcp/#replay-b7a78a40c7f70d56) · [Turn-by-turn measurements](changed-controls.json) · [Original camera images, requests and organizer files](https://github.com/lucronn/sdcp/releases/download/prepared-game-rules/changed-controls.tar.gz)

## What else the public download passed

- On four standard games, all 596 inputs and decision pictures matched the earlier player on Mac and on Ubuntu. The new package passed 892 installed tests. Both Ubuntu offline save layouts produced the expected Parquet file. [Qualification](qualification.json) · [Ubuntu records](../ubuntu-stock.json)
- Private Kaggle version 1 completed with CPU only and internet disabled. On native Ubuntu the notebook returned by Kaggle replayed 32 episodes in forward and reverse order. All 6,418 replies per order matched the walking-cost planner. Compared with the preceding public notebook, the 36 changed replies per order all belonged to the warehouse. [Hosted receipt](../hosted.json) · [Native Ubuntu run](https://github.com/lucronn/sdcp/actions/runs/51892857549)
- In a separate game the character initially covered one of four targets. Moving exposed it, and the player finished in 6.4 seconds. The regular practice command repeated the camera run’s 59 decisions and pictures. With documented controls it read all 216 valid instructions and waited on all eight ambiguous ones. [Hidden-target result](hidden-target.json) · [Control readings](https://github.com/lucronn/sdcp/releases/download/prepared-game-rules/worded-briefs.tar.gz)

A clean workspace and the normal contest workspace both installed the published notebook. The normal entry replayed the covered-target game and repeated all 59 decisions and pictures, including the winning picture at 6.4 seconds. [Public installation and practice receipt](installed-entry.json)

## Reproduce the result

Download the assets from the two releases into separate folders. The earlier folder needs the notebook, source, both stock archives, Ubuntu episode-boundary archive and worded-briefs archive. The new folder uses the assets listed in the checksum manifest. Run `python check_release.py EARLIER_FOLDER NEW_FOLDER` with the practice Python environment. It reconstructs both players' results from the original frames, requests, keys and organizer records. [Earlier release](https://github.com/lucronn/sdcp/releases/tag/pictured-warehouse-movement) · [New download and assets](https://github.com/lucronn/sdcp/releases/tag/prepared-game-rules) · [Checksums](../archives.json)
