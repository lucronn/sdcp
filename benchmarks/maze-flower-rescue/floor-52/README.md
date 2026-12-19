# Two ways to approach the floor-50 flower

In the 4,056-point July run the player had nine charge when it turned down toward a flower. Right and down both put it four moves from the nearest flower. Right kept a route to the stairs with **seven charge**. Down kept five. The original game picture shows the entire board at that decision. [Starting picture](floor-50-turn.jpg)

![Two seven-step routes from the same floor-50 picture](approaches.png)

The player walked seven steps, picked the flower from its left side, and reached floor 51 with five charge. On the flower positions recorded during those seven steps, it could also have reached the tile above the same flower. Picking from there would have left a route to the stairs with seven charge. Only the left-side approach was played. Changing the player's path can change where a flower goes. [Recorded controls and route calculation](measurements.json)

| Moment on floor 52 | Charge shown | Steps to nearest battery | Extra charge needed for a route through a battery to the stairs |
| --- | ---: | ---: | ---: |
| First complete board | 11 | 13 | 2 |
| After the first flower | 16 | 17 | 1 |
| At the 4,056-point peak | 11 | 23 | 12 |

The 63 complete floor-52 board readings all agree on the walls, batteries and stairs in the original peak picture. The player collected two flowers there and eventually ran out of charge. Reaching the first battery with 13 charge is a calculation on that map. A fresh game is needed to show whether a different floor-50 approach reaches floor 53 or beats 4,056. [Original peak picture](../july/pictures/eb188a12752ed7b7a309c6a8b0d5c80e61784892e4527e92b76165ae77cac42f.jpg)

With Pillow and Polars installed, run `python routes.py` to check the controls, the two walks and the battery budgets. Run `python figure.py` to redraw the routes.
