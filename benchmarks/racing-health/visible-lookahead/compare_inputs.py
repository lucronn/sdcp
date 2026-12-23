"""Replay the first 62 Linux commands, then exchange the two real picture sequences at frame 252."""
import argparse
from functools import lru_cache
from hashlib import sha256
import json
from pathlib import Path
import sys
from types import SimpleNamespace

STUDY = Path(__file__).resolve().parent
EVIDENCE = STUDY/'first-different-turn'
sys.path.insert(0,str(STUDY.parent/'visible-cap'))
from race_packets import CATALOG, restore


def cross(root):
    source = root/'players'/'release'
    assert sha256((source/'agent.py').read_bytes()).hexdigest()==json.loads((STUDY/'builds.json').read_bytes())['release']['agent']
    sys.path[:0]=[str(source),str(root/'players'/'kit')]
    from agent import Agent
    race = root/'f'/'f-release'
    facts = json.loads((EVIDENCE/'comparison.json').read_bytes())['release']

    @lru_cache(maxsize=160)
    def photo(directory, key):
        data=(directory/(key+'.jpg')).read_bytes()
        assert sha256(data).hexdigest()==key
        return data

    catalog=None
    prefix=[]
    for record in map(json.loads,(race/'packets.jsonl').read_bytes().splitlines()):
        catalog=record.get(CATALOG,catalog)
        packet=restore(record,catalog,lambda key: photo(race/'pictures',key))
        if record['frame']==facts['frame']:
            break
        prefix.append(packet)
    assert len(prefix)==facts['earlier_matching_commands'] and packet['frame']==252
    mac=json.loads((EVIDENCE/'mac-packet.json').read_bytes())
    packets={'mac':restore(mac,catalog,lambda key:photo(EVIDENCE,key)),'linux':packet}
    outcomes=[]
    for fields in packets:
        for images in packets:
            driver=Agent()
            for step in prefix:
                driver.step(SimpleNamespace(**step),catalog)
            request=packets[fields].copy()
            for name in ('image','frames','history'):
                request[name]=packets[images][name]
            result=driver.step(SimpleNamespace(**request),catalog)
            matches=[host for host in packets if (result.tool,result.params)==(facts[host]['tool'],facts[host]['params'])]
            assert matches==[images]
            outcomes.append(dict(prior_requests='linux',other_fields=fields,final_pictures=images,
                                 matched_recorded_command=matches[0]))
    return outcomes


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('verified_folder',type=Path,help='Output directory created by verify.py')
    a=cli.parse_args()
    print(json.dumps(cross(a.verified_folder.resolve()),indent=2))
