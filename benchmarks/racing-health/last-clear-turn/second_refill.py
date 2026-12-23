"""Independently test what happens when the next pictured pickup is removed from the planner."""
import argparse
from pathlib import Path
from probe import capture, diagnostic_source, game

SAMPLES = {344:('e05463bd7c5bc35d5cc02cdb22fb69e81f906d884c98ff672618fd6696d3f342',(153,104,161,112)),
           348:('61cf7ad052b579a8055103b39b1ae5bfc933f15953330df975c3e1934ac3c564',(153,128,161,136))}
CASES = {'control':(), 'at344':(344,), 'at348':(348,), 'both':(344,348)}


def intervention(case):
    source=diagnostic_source('284-idle')
    samples={t:SAMPLES[t] for t in CASES[case]}
    if not samples:
        return source
    return source + f"""
# Diagnostic only. Remove the named square from an exact registered camera.
from hashlib import sha256 as _probe_hash
_probe_course = track_course
_probe_squares = {samples!r}

def _without_one_square(line, hazards, pickups, player, obs, scroll_speed, **prices):
    sample = _probe_squares.get(obs.frame)
    if sample is not None and _probe_hash(obs.image).hexdigest() == sample[0]:
        pickups = pickups.copy()
        pickups.paste(0, sample[1])
    return _probe_course(line, hazards, pickups, player, obs, scroll_speed, **prices)

track_course = _without_one_square
"""


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('root',type=Path)
    mode=p.add_mutually_exclusive_group(required=True)
    mode.add_argument('--play',action='store_true');mode.add_argument('--batch',choices=CASES)
    a=p.parse_args()
    if a.play:game(a.root.resolve(),'s','player',minutes=2/3,seed=410563)
    else:capture(a.root.resolve(),a.batch,cases=(a.batch,),intervention=intervention,runner=__file__)
