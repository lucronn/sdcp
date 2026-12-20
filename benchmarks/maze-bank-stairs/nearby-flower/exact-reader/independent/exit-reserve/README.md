# Can the maze player afford one more move?

Two new players reached **floor 52** on their first life and scored **3,640**. Their experimental parent ran out on floor 13 on its first life and peaked at 744 across ten minutes. The installed player still leads with **3,692**. It had 71 food on floor 52. Both new players had 70. The game multiplies food by floor. [Original score picture from both trials](floor-52.jpg) · [Installed and parent runs](../november.json)

![Ten-minute November score histories for each trial alongside the parent and installed player](score-history.png)

The change lets the player keep a route to the stairs when a flower chase would spend its last spare charge. It looks at the flowers, batteries and walls on the current board. I tested two versions on the November 11 development layout. One checks if a flower could be caught within two moves. The other looks one move further. The notebook identities and expected first differences were public before either game. [Registered protocol](protocol.md) · [Policy change](build.py)

| Ten-minute Mac game | First change from the parent | First-life peak | Best score | Turns delivered |
| --- | --- | ---: | ---: | ---: |
| Experimental parent | — | 234 | 744 | 2,994 / 2,999 |
| Two-move trial | Floor 11 at 76.6 s | 3,640 | 3,640 | 2,999 / 2,999 |
| Three-move trial | Floor 13 at 94.2 s | 3,640 | 3,640 | 2,999 / 2,999 |
| Installed player | Floor 11 at 76.2 s | 3,692 | 3,692 | 2,999 / 2,999 |

The two-move player saw seven charge and five steps to the stairs. It went up. The three-move player preserved the parent's food chase on floor 11. On floor 13 it saw nine charge and seven steps to the stairs and went right. In each case the organizer acknowledged the changed arrow on the next turn. The player appeared on the expected tile 0.4 seconds after the decision. [Two-move pictures and receipts](two.tar.xz) · [Three-move pictures and receipts](three.tar.xz) · [Two-move comparison](two.json) · [Three-move comparison](three.json)

Both entered floor 14 with 18 food. The two-move player had 14 charge there, and the three-move player had 12. Align the two games at that entrance and their next **1,402 decisions** through depletion all match. On floor 20 both reached 49 charge. From that point the last **1,224 picture hashes and controls** matched, and their original peak and depletion JPEGs are byte-for-byte identical. [Aligned first lives](first-lives.json)

The public practice kit returned no official score reading and wrote 0.0 to each Parquet file. The table reports scores read from the original game pictures. [Practice score output](../../../../../submission-output/) · [Verification code](verify.py)

## Four starter games on Linux

Both notebooks matched the parent's July 23 results in all four thirty-second games on the existing Linux desktop. Each delivered **596 of 596 turns** with clean controls. Off Line showed 169 points, the maze showed 20, and Asteroid Capitalist showed $550. In Cavebots each paid for two buildings and spent 29 seconds in the observed battle. [All eight games checked against the parent](circuits.json) · [Two-move original](two/linux/ordinary.tar.xz) · [Three-move original](three/linux/ordinary.tar.xz)

The ordinary notebook builder reproduced both candidates byte for byte on both hosts, with all six native helpers. Each candidate passed 369 Mac tests and 355 Linux tests. Linux used the frozen parent's source checkout for its suite. Its older default practice checkout builds an earlier notebook. Both installed registries still point to `f19c42c1`. [Mac build and suite](mac-checks.json) · [Linux build and suite](linux-checks.json)

## The next move to test

Five archived games of the installed player contained four distinct choices meeting the proposed rescue rule's conditions. The exception would allow three chases that actually gained food in four arrows. It would retain the exit at the July junction where the installed player used its last seven charge. Three examples informed the rule. A different floor-13 picture from the installed player's November run was the only additional qualifying case. October and February supplied none. The follow-up notebook kept the November food and took the July exit in two full games, scoring 3,692 and 4,266. [Both full games](short-rescue/) [Frozen survey rule](chase-survey.md) · [Five-game results](chase-survey.json) · [Three original junctions](three-chases.json)

## Reproduce the comparison

Run `python verify.py two`, `python verify.py three` and `python compare_lives.py` here with Pillow and Polars. Each full-game check reads the opening layout from its JPEGs, checks delivered frames against the organizer, and reads the score and depletion pictures. Run `python check_circuits.py` for the Linux comparisons. `python figure.py` redraws the score histories from the original turn logs. [Boundary tests using both actual notebooks](policy-cases.json)

Run `python three_chases.py` and `python survey_rescues.py` to repeat the five-board analysis from this checkout. The exported functions reproduced the full frozen notebook's two reports byte for byte. [Exported chase functions](chase_helpers.py) · [Source identity check](extract_chases.py)
