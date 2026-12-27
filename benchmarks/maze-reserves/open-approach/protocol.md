# Is walking toward the flower helping?

I stopped SDCP from taking the same round trip twice. Watching the first trip, I wondered why it needed to go at all. [Earlier comparison](../second-return/README.md)

On the December 6 practice board the player went up and straight back at 200.6 seconds. It had 15 charge and needed eight steps to get to the stairs. Up left it nine steps away with 14 charge. The player eventually ran out on floor 25, two steps short of the battery.

The player already searches five moves ahead for a way to catch a moving flower. I’m using that search to compare the proposed step with the best route to the stairs. I only switch when the approach spends extra charge, the search can find a catch starting with the exit move and it finds none starting with the approach. Nearby batteries, immediate rescues and incomplete pictures keep the earlier choice. I check the next picture after one step. The search can be wrong about where a flower will go. [Change](approach.patch) · [Tests](test_open_approach.py)

- Test the [new player](candidate.json) on the first four minutes of December 6, 2035 on Ubuntu. The [earlier player](../second-return/candidate.json) already has a complete recorded game there. This comparison uses the known board and runs separately from the [four new boards](../second-return/fresh-boards.md).
- Check 102 organizer files, the installed player, notebook and source, and all 1,062 tests. Check the date, seed and opening. Require the same first 1,002 replies and 1,003 pictures through frame 4,012 with Down replacing Up. Reproduce all 1,199 replies on the original pictures and check all 1,198 following receipts. Measure the actual landing, charge at the stairs, pickups and highest score.
- Require all 3,597 earlier replies on the December 3–5 recordings. To try fresh boards I need a score above 1,075 and at least floor 25. I’ll keep the selected notebook through this test.
