# The warehouse player is now the contest download

The public practice download now learns mirrored arrow keys from the character’s actual movement. On a separate warehouse with a target hidden under the starting character, the downloaded player uncovered it with one step and parked all four crates in **6.4 seconds**. I ran the regular practice command separately. All 59 actions and decision pictures matched the camera run. [Download the notebook](https://github.com/lucronn/sdcp/releases/download/pictured-warehouse-movement/sdcp-contest.ipynb) · [Watch the earlier mirrored-board comparison](https://lucronn.github.io/sdcp/#replay-ab3e1993393e969e) · [Hidden-target evidence](hidden-target.json)

Across Off-Line, Blarglike, Cavebots and Asteroid Capitalist, all **596 inputs and 596 pictures** matched the previous download on Ubuntu. The Mac repeat also matched all 596. Each game had a 30-second clock. “Inputs / pictures” below counts matching tool replies and decision-time JPEGs. The last column gives the Ubuntu practice reader’s result. Both notebook versions had the same result in each Ubuntu game. [Ubuntu circuit](ubuntu-stock.json) · [Mac circuit](mac-stock.json) · [Organizer run on Ubuntu](https://github.com/lucronn/sdcp/actions/runs/51884864580)

| Game | Ubuntu inputs / pictures | Mac inputs / pictures | Trial's practice reading |
| --- | ---: | ---: | --- |
| Off-Line | 149 / 149 | 149 / 149 | 168 points |
| Blarglike | 149 / 149 | 149 / 149 | 20 points |
| Cavebots | 149 / 149 | 149 / 149 | 29.0 seconds |
| Asteroid Capitalist | 149 / 149 | 149 / 149 | 540 dollars |

I also repeated the preceding release’s instruction test on the same saved picture. The new notebook chose the correct key for all **216** complete descriptions and waited in all **eight** ambiguous or unrelated cases. [Compared replies](briefs.json) · [Original camera](https://github.com/lucronn/sdcp/releases/download/named-movement-keys/mac-legend-walk.tar.gz)

Only the crate-puzzle cell changed among the 27 notebook cells. The installed candidate passed 888 tests. On 32 archived practice episodes in forward order the new notebook made the same **6,418 decisions** as the preceding release. It also matched all **6,418** in reverse episode order. The comparisons include the tool and its complete parameters on each identical organizer request. [Source comparison](identity.json) · [Per-episode counts](compatibility.json) · [Ubuntu replay](https://github.com/lucronn/sdcp/actions/runs/51885001196)

The private Kaggle CPU save completed with internet disabled, the competition attached, and six native helpers compiled. I downloaded the saved version, compared all 27 cells, and checked the Parquet output. Its row is the ordinary save placeholder. Both standard organizer save layouts also passed. This qualification establishes the practice download. Ranked performance remains unmeasured. [Kaggle receipt](../hosted.json) · [Selection checks](qualification.json) · [Raw public downloads](https://github.com/lucronn/sdcp/releases/tag/pictured-warehouse-movement) · [SHA-256 manifest](../archives.json) · [Issue 242](https://github.com/lucronn/sdcp/issues/242)

To rerun the source comparison, give `python check.py identity BEFORE AFTER identity.json` directories containing the two released notebooks and source archives. For the historical comparison, extract both releases’ `ubuntu-boundaries.tar.gz` and run `python check.py history BEFORE_LEDGERS AFTER_LEDGERS compatibility.json`. Run `python check.py qualification qualification.json` in this directory to evaluate the published results.

## Public practice entry

After the release changed, I downloaded it into a fresh workspace and refreshed the usual practice link on my Mac. Both resolved to the same notebook. Playing through that link reproduced all **59 decisions and pictures**, including the **6.4-second win**. [Installed-entry receipt](installed-entry.json) · [Repeat the check](installed_entry.py)
