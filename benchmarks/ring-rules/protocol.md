# Can the player recognize the same ring puzzle in new words?

The issue 375 notebook missed every ring rewrite in [the earlier test](https://github.com/lucronn/sdcp/tree/main/benchmarks/rewritten-objectives). I’m using those six examples for development. I’ll keep its 40 original decisions and use the same camera and tools for every wording check. At the first different move I’ll stop the replay and record both actions.

An independent writer saw only the original goal and a description of the task. The unopened set contains 24 equivalent descriptions and 24 incompatible ones. I’ll publish a hash of the revised player before opening the file. I want all six known cases, at least **18 of 24** fresh equivalents, an improvement over the parent and zero false accepts on the incompatible instructions. A match requires all 40 moves. For incompatible instructions I’ll check both puzzle selection and the first move.

For the browser comparison I’ll use the first and third known rewrites for the three and five rings respectively. I’ll retain the setup sentences, viewports, seeds and game lengths from [the two existing practice cases](https://github.com/lucronn/sdcp/blob/main/benchmarks/ring-stacking/brief/cases.json). Run parent then trial for three rings, trial then parent for five. Each pair must start with the same picture. Require the rightmost stack in **7 and 31 legal drops**, two confirmed setup clicks for five rings and no input timeouts.

I’ll also check the other 42 goals, all 48 control rewrites, 1,112 installed tests, 596 public starter moves and pictures and the 1 MiB upload limit. A private offline Kaggle save, downloaded files and replay are required for hosted selection.

- Parent notebook SHA-256 `912e362af6460b1412b4bd34f5e206d4d48f55b92180bd7eb3a47abda1f9043f`
- Independent set SHA-256 `5b82beea92b8ba2d6271b8e25c788e90003333ca5202e52ce996b761daee3eb8`
- Development descriptions SHA-256 `1604055ce610fbb9a65fa2452e855de7aee2f0331c1c101d47703cf7907dc380`
- Original ring camera request log SHA-256 `cccaaefbbe8a5353cf5d813f331d1a02c459cd0ebdbe4b10179ab7f4aa3ee8fa`
