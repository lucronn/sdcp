# Can the contest player cross moving traffic and water?

Use the unmodified p5.js game at Coding Train revision `ec7b2c69`. Its scripts and libraries run locally. The game title, ID and genre are withheld. The only instructions are how to move and the objective of crossing roads and riding logs to the far bank. [Upstream game and source](https://github.com/CodingTrain/Frogger/tree/ec7b2c6995bb89dcf63a84de4bfe09c137807f1a)

The released notebook is `191f99072b60ac861e339a7dc93e1c97eda0ba595349c4ac917c12d43e95cdc3`. Keep its first 30-second game at 720 × 640, practice date December 22, 2026, salt `lanes-dec22`. For the second pair use 900 × 720, February 25, 2027, salt `lanes-feb25`, and a second wording of the controls. Freeze the candidate before anyone analyses the second board. Check whether distinct seeds produce distinct visible traffic.

Count a crossing when the original camera shows the player leave its starting bank and reach the opposite bank. Report the furthest row, visible resets, distinct first pictures, all 149 expected turns, accepted controls and organizer failures. To advance, the candidate must cross both boards at least once, improve the total crossing count, and deliver all turns cleanly. Default selection also requires both saves and the usual four short stock games.
