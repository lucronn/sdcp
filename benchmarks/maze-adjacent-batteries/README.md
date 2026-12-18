# When the maze agent walks past a battery

On the March maze, the two notebooks saw the same first 282 pictures and made the same 282 moves. At 56.6 seconds both saw a battery one square to the right. The selected agent walked up. The trial took the battery. Two pictures later the selected agent had 19 charge, the trial had 25, and both had 12 nutrients.

![The original game pictures of the shared starting position and both results, with the pictured battery square outlined.](pickup.png)

The trial reached floor 7 at 59.6 seconds with 29 charge. The selected agent got there at 60.8 with 25 charge. Two minutes in, the scores were **408 on floor 17** and **384 on floor 16**, both with 24 nutrients. The practice gateway provided zero in its score field. These scores come from the original game screens. [Selected March game](march-selected.json.gz) · [March trial](march-trial.json.gz)

## Did it score more?

| Two minutes per notebook | Selected peak | Trial peak | Scheduled pictures per notebook |
|---|---:|---:|---:|
| March 11 | 384 | 408 | 599 of 599 |
| June 21 | 312 | 312 | 599 of 599 |
| Combined | 696 | 720 | 1,198 of 1,198 |

On June 21, the first 541 decisions matched. The trial turned right on floor 12, gained five charge, and reached floor 13 with 35 charge at 114.0 seconds. The selected agent got there with 33 at 114.6. Both peaked at 312 with 24 nutrients. The combined gain of **3.45%** fell below the 5% criterion I set before the games. I kept the existing contest notebook and saved the trial separately. [Selected June game](june-selected.json.gz) · [June trial](june-trial.json.gz) · [Full comparison](results.json)

The checker confirmed two of the three redirected arrows as battery pickups. On the third it saw the player on the battery square and charge rise from 37 to 42. Elsewhere on the board the game printed “+5 Battery.” The lettering pushed one tile's wall-color reading from 39 to 71, above the cutoff of 65. It returned to 39 within 0.4 seconds. That temporary floor-to-wall classification excluded the pickup from the count. [Tile measurement](terrain_levels.py) · [Original pictures](pictures) · [Selection criteria](experiment.json)

![The same tile before, during and after the game's pickup message. The highlighted tile's wall-color reading crosses the threshold while the text is visible.](pickup-message.png)

The staged notebook also played all four games on the Linux VM. It received 594 of 596 scheduled turns. Both missing pictures were in Blarglike, at frames 8 and 80. The two preceding exchanges took 169.62 and 151.31 ms. The regression suites passed 335 tests on Mac and 275 on the Linux practice installation. Both machines retain the original selected notebook. [Linux circuit](linux-circuit.json.gz) · [Mac suite](mac-suite.json) · [Linux suite](linux-suite.json) · [Selected and staged notebook hashes](selection.json)

## Choosing the arrow

In two older March games I found 30 moves onto empty floor with a battery adjacent to the player and room for its full charge. The trial changes nine. In each of those nine, the stationary route after the battery reaches the stairs in two fewer moves with two more charge. The moving flowers can still change how a room plays out. [Original historical decisions](historical-decisions.json) · [Earlier game ledgers](../fresh-maze)

The trial uses the pictured player, walls, stairs, batteries and flowers. It compares the existing arrow with stepping onto the adjacent battery. The new route must either deliver more charge to the stairs or deliver the same charge in fewer moves. It also has to preserve the existing three-turn estimate for each nearby flower. Direct harvests, stairs and wall turns keep their original arrow. After a switch, the player waits for the next pictured result before issuing another move. [Participant change](candidate.patch) · [Independent cell-by-cell route check](route_oracle.py)

## Reproduce the evidence

Run `python3 benchmarks/maze-adjacent-batteries/check.py` from the public checkout with Pillow installed. It recomputes the historical alternatives, pairs every issued action with the next available game receipt, checks the actual redirects against a separate route search, and reads the retained JPEGs with the published maze pixel reader. To verify a pickup, the player must reach the pictured battery square with the expected charge, the same food and floor, and consistent terrain. The checker rejects a missing picture, a bad acknowledgement, an incorrect charge and a changed floor in copies of the confirmed pickup. [Verifier](check.py) · [Image reader](../maze-exits/maze_pixels.py)

To run another pair, build the notebook after applying the candidate patch to the recorded source revision, then use `play.py PROJECT OFFICIAL NOTEBOOK NEW_OUTPUT YYYY-MM-DD` with the practice Python. The observer retains states and JPEGs around nearby batteries. In the staged notebook the participant observer logs each alternative before the ordinary reserve safeguard. The game's received control and the subsequent picture determine the outcome. The March control ran before the callback observer was installed. Its ordinary action ledger and image witness ran throughout. [Game runner](play.py) · [Callback observer](serve_choices.py) · [Notebook identities](identity.json) · [Criteria recorded before the trial](https://github.com/lucronn/sdcp/issues/23)
