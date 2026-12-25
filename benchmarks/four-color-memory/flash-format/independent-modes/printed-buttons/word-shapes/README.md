# Reading whole words on a control

The released contest player found three of the six available targets on the earlier Chromium menus. Five different cuts of the same screen sometimes read the final letter of a word as a dotted “i” or split an ordinary letter gap into a word space. The first revision measures the typical gap on that line and retains the visible ambiguity between an uninterrupted uppercase I and a lowercase l. A button that could be the target can still block a selection. Only the button reader changed in the 27-cell offline notebook. [Source change](reader.patch) · [Frozen notebook](candidate.json)

| Identical input pictures | Released reader | First revision | Wrong choices |
| --- | ---: | ---: | ---: |
| Six available targets used in development | 3 | 6 | 0 for both |
| Eight available targets on new layouts | 0 | 3 | 0 for both |
| Six new absent or ambiguous requests | 6 withheld | 6 withheld | 0 for both |

The new layouts were rendered after the notebook was frozen. The revised reader found three new targets and missed five. All three earlier absent or duplicate requests also remained unselected. The newer comparison treats these pictures as regression cases. [All new answers](held-out.json) · [Actual new pictures](held-out-pictures.zip) · [Earlier menus](development.json) · [Registered layouts](panel.py) · [Scoring method](score_cards.py)

In ordinary timed Mac play, both notebooks stayed at the renamed menu for all 149 turns. On the unchanged menu, both cleared six rounds. Both versions received all 596 pictures in every game. [First real games](mac-games.json) · [The second change that started the game](other-button/) · [Issue 228](https://github.com/lucronn/sdcp/issues/228)
