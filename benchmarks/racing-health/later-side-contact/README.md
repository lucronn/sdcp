# Does the wider turn buy the car any time?

On road 669952 the ordinary steering program would skim an orange obstacle on its third tick. The wider turn cleared all four. On 467903 both programs touched the extra pixel on the very first tick. Going up shortened the predicted contact but could not avoid its onset. [Opening turn on 669952](../opening-right-tick/pictured-paths.json) · [Both projected paths on 467903](../opening-up-tick/pictured-turn.json)

This candidate checks the time to the first side contact for both programs. It changes a turn only when the new program earns at least one additional clear tick and its normal car body stays clear throughout the four-tick window. It uses the obstacle in the current camera, its measured movement and the controls the game has already accepted. [Exact participant change](planner.patch) · [Frozen notebooks](builds.json)

## Registered road comparison

Play twelve two-minute pairs on hosted Linux. The first four repeat roads 669952, 680443, 518136 and 467903. On 669952 require a later and higher-scoring first life, a higher best score and fewer crashes than the selected release. Require at least the released score and no more crashes on each other familiar road.

Run the eight fresh pairs regardless of the familiar result. The eight layout seeds were drawn before either candidate played them, and the camera openings must distinguish them from one another and the 46 earlier roads. Compare total best-life points, total crashes and retention of each clean finish. Require at least as many points, no more crashes and all previously clean finishes. All clocks must complete. Keep the first recordings and permit one paired repeat for a missed decision. A new selected download would also require the other 42 known roads, both save layouts and the three other stock games. [Twelve registered seeds](roads.json)
