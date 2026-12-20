# Can the maze player afford one more move?

The experimental player used to spend its last two spare moves chasing a flower on the November board. Its first life ended on floor 13. I tried giving it a way out. If the board shows a route to the stairs and the chase offers no catch in the next two moves, it takes the exit route. [Registered rules and comparison](protocol.md)

The first ten-minute run scored **3,640**, up from its parent's **744**. It reached floor 52 on its first life and answered **2,999 of 2,999** turns. It had 70 food on that floor. The installed player had 71 and scored **3,692**. The game multiplies food by floor. [Original run](two.tar.xz) · [Score, movement and controller receipts](two.json)

At 76.6 seconds both the parent and trial saw seven charge and five steps to the stairs. The parent went down. The trial went up. The next pictures show it moved one tile and spent one charge. Compared with the installed player, it finished floors 11 and 12 two food behind. From floor 13 through floor 52 it finished each floor one food behind. [First differing picture and recorded food differences](two.json)
