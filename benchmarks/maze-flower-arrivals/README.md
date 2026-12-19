# Trying a flower seen on two earlier visits

On April the player reached the same battery three times. Each time a flower moved into the empty square to its right as it stepped up. At the third visit, the ordinary move could leave 31 charge at the exit. Trying the flower could leave 29. The player went up. All 2,999 returned controls and the corresponding game pictures matched the parent notebook, and both scored **320**. The selected notebook scored **352**. [Three visits and exit costs](april-fork.json) · [April game ledger](april/run.json.gz)

![Two crops of the third visit, with the same square outlined before and after the ordinary move](april-fork.png)

The first replay suggested the player would turn right. Its motion ledger omitted the board when the battery hit zero on floor 15. Restoring the saved picture from that moment let the frozen agent learn the 31-charge reserve. Adding that one picture removed the April flower offer. Leaving it out while restoring the other depletion pictures brought the offer back. Mac and Linux reproduced both outcomes. [Original depletion picture](april/pictures/34f1ef6b9575d249209e8cf5880c15a6bedc7ba74df65acba07ed3ce8a8fd978.jpg) · [Repaired replay](restored-mac.json) · [Independent calculation from five room crossings](april_fork.py)

On September the agent tried the same interception twice. On two earlier visits, it went up and the flower moved into the empty square to its left. At **437.4** and **566.4 game seconds**, the player stepped into that square. Both times the flower moved down. The nutrient count stayed at **7** and charge fell from **40 to 39**. [All four visits](september-step.json) · [Organizer controls and game pictures](september/run.json.gz)

![The player and flower take different paths on the third September visit](september-step.png)

I checked how pickups actually worked in the two full parent games. Across **181** one-nutrient increases on consecutive pictures of the same floor, every successful arrow pointed at a flower already beside the player. The player stayed on its square as the counter increased. April supplied 86 examples and September supplied 95. [Controls and original example pictures](harvest-controls.json) · [Independent checker](harvest_controls.py)

| Ten-minute organizer practice | Selected peak | Frozen trial peak | Decisions delivered | Action errors |
| --- | ---: | ---: | ---: | ---: |
| April 17 | 352 | 320 | 2,999 / 2,999 | 0 |
| September 16 | 1,504 | 1,504 | 2,992 / 2,999 | 0 |

The September peak was already on screen at **396.2 game seconds**, before the changed arrow at **437.4**. The September gateway missed 7 scheduled decisions. April missed its score cutoff, so the published rules called for no repeats or selection change. Both full games ran on the Mac. Linux independently replayed the frozen code and decoded the depletion pictures. These are local organizer practice scores. [Both game results](results.json) · [Selection on both hosts](registries.json) · [Criteria registered before the games](https://github.com/lucronn/sdcp/issues/33#issuecomment-7859368746)

Run `python evaluate.py`, `python april_fork.py`, `python september_step.py` and `python depletions.py` with Pillow and Polars to recheck the actions, scores and pictured evidence. The original notebook replay used the motion ledger throughout. Its ten-minute April and September results and the two earlier March ledger results are retained alongside the corrected two-host replay. [Original replay](mac-replay.json) · [Linux replay after restoring the depleted boards](restored-linux.json) · [Frozen participant change](arrivals.patch)
