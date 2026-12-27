# Will the player set up the requested puzzle?

The current player's planner can solve a five-ring stack. Its setup rule only recognizes four. The trial reads the requested number and checks each increase in the camera before asking for another. It also avoids resizing once the first transfer starts. [Source change](count.patch) · [Receipt and count checks](test_requested_count.py)

- Selected contest notebook `002b2c35356d0091b048ae0019b7cbc28874379f755083154b635d61965827a5`
- Trial notebook `d259d932529c08d3898c27f65421febff2427f56cf4b47df8b9ffdeb015044de`

## Before the first games

Use the original [Douile puzzle](https://github.com/Douile/tower-of-hanoi/tree/492a3f0a43fa25b65c10bf42a3c24b926fd10c7a) from the [earlier course](../stage.py). Stage the local game under a neutral title with the [pinned organizer](../../submission-output/public-roster/hosted-linux/inputs.json). Only the opening brief specifies the requested size. The participant sees the organizer pictures and receipts. Give each player its own game and the same initial picture within a pair.

Use the [fixed order, seeds, viewports and wording](cases.json) on Mac and Ubuntu, with separate runners per Ubuntu pair. Retain every first attempt, including incomplete games. Play the selected notebook first on the square board with five rings (65 seconds), then the trial first on the wide board with six disks (120 seconds). Use 20 game frames per second and a decision every four frames.

## Development decision

Require all of the following.

- A clean build from the public source and a complete installed test run on both hosts.
- On both hosts each trial must complete its requested stack, improve upon the current notebook, and answer all scheduled decisions with a clean organizer result and every available receipt. Report incomplete baseline attempts.
- A separate picture reader must find the default three rings and each subsequent size. Check each delivered plus click against the visible control, then see the next size before the next setup click or lift. Require exactly two increases for five and three for six.
- Check every lift and legal transfer against delivered Space actions and original pictures. Require a stable finish with the requested number on the rightmost peg in the minimum 31 and 63 drops respectively. A smaller solution fails even if the game celebrates.
- Replay two prior three-ring and two four-ring wins and the 596 public starter requests. Require all commands to match the current notebook.

These are additional public practice games. The contest release has its own selection and hosted tests.
