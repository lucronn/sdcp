# Catch the missing reader before the game starts

The first July build passed 361 Mac tests and 350 VPS tests, then scored zero. A method in the submitted player imported `MazeBoardFilter` from a JPEG module that did not provide it. I added two tests to the contest project’s ordinary suite. One builds the current notebook and resolves named imports between its packaged Python files in a fresh interpreter. The other checks that an import inside a method can fail even when importing the module itself succeeds. [Normal suite test](../test_notebook_imports.py) · [Shared import checker](../notebook_imports.py)

| Notebook rebuilt with the normal builder | Mac | VPS |
| --- | ---: | ---: |
| Selected | 363 passed | 352 passed |
| First integration | 1 failed of 363 | 1 failed of 352 |
| Corrected | 363 passed | 352 passed |

Both failing suites name `jpeg_rows.MazeBoardFilter`. Each rebuilt notebook matched its recorded digest. The normal editable checkouts also passed all 363 Mac tests and 303 VPS tests. The VPS qualification checkout contains more tests than its editable project. [Mac results and logs](mac/) · [VPS results and logs](linux/)

The first attempt to run the isolated suites omitted the organizer kit from the Python path and produced 21 setup errors on both hosts. The runner now checks for the kit and passes its path to ordinary test discovery. The six results in the table use that runner. [Reproduction script](run_suites.py)

In the contest project, run `python -m unittest discover -s tests -p test_notebook_imports.py` to check the actual build. In this public directory, `python check.py` verifies the archived test logs, notebook identities and checker hashes. GitHub also runs the method-local import regression on every push.
