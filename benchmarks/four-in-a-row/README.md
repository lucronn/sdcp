# Four in a row from the contest camera

[Watch the 20-second replay](four-in-a-row.mp4) · [Download the original games](https://github.com/lucronn/sdcp/releases/download/column-game-trial/column-games.tar.zst)

The selected notebook did nothing for 30 seconds on both boards. The trial drew its first game in **8.6 seconds**. Against a different author’s offline opponent, it put four red discs in a row in **3.35 seconds**. I checked all 29 of the trial’s drops across the two completed rounds against accepted clicks and the original pictures. Each player answered all 149 turns in each game. [Six original game records](games.json) · [Qualification](qualification.json) · [Frozen trial](https://github.com/lucronn/sdcp/releases/tag/column-game-trial)

The first implementation uses a dashed grid. The second draws circles on a canvas. Both notebooks got a short brief about dropping a disc into a column. The organizer withheld the title, game ID and genre. I published the trial notebook before opening the second game. [Development opponent](https://github.com/BanhmiDev/connect-four-js/tree/ad421c5dc509dea820b743a6cf3cd3adb078e426/plain/alphabeta) · [Independent opponent](https://github.com/marcomelilli/four-in-a-row-js-minimax/tree/875faeaeb266900d6e95ef5181f75664a5ea6a05) · [Freeze record](https://github.com/lucronn/sdcp/issues/190#issuecomment-8023579112)

| Game | Selected player | Trial player | Pictured result |
| --- | ---: | ---: | --- |
| First opponent | 0 drops | 21 drops | All 42 spaces filled, draw |
| Independent opponent, original CDN URL | 0 drops | 1 drop | Computer made no reply |
| Independent opponent, exact dependency served locally | 0 drops | 8 drops | Four red across the second row from the bottom |

The first canvas run kept the upstream page’s external jQuery URL. The trial placed one disc and waited for the rest of the round. For the offline pair I mirrored the same jQuery bytes, checking them against the original HTML integrity attribute. Both notebooks faced the original opponent at its default depth. [Original URL and local copy](stage.py) · [Report before the offline trial](https://github.com/lucronn/sdcp/issues/190#issuecomment-8023628354)

The package passed 779 tests after its six native helpers were installed. A first source-only test invocation omitted those helpers. The game evidence qualifies this notebook for the four standard practice games and both save layouts. [Tested notebook and source identities](notebooks.json) · [Package](package.json)
