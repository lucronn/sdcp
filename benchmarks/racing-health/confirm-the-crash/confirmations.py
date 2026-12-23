"""Replay the candidate on its actual organizer packets and record when wider steering enabled."""
from functools import lru_cache
from hashlib import sha256
import json
from pathlib import Path
import sys
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'visible-cap'))
from race_packets import CATALOG, restore


def trace(race):
    from agent import Agent

    @lru_cache(maxsize=64)
    def photo(key):
        data = (race / 'pictures' / (key + '.jpg')).read_bytes()
        assert sha256(data).hexdigest() == key
        return data

    player = Agent()
    catalog = None
    events = []
    enabled_at = None
    packets = (race / 'packets.jsonl').read_bytes().splitlines()
    turns = (race / 'turns.jsonl').read_bytes().splitlines()
    for wire, logged in zip(packets, turns, strict=True):
        packet, turn = json.loads(wire), json.loads(logged)
        catalog = packet.get(CATALOG, catalog)
        obs = SimpleNamespace(**restore(packet, catalog, photo))
        driving = player.race_scroll.saw_car
        was_enabled = player.race_scroll.retry_clearance
        action = player.step(obs, catalog)
        assert (obs.frame, packet['image'], action.tool, action.params) == (
            turn['frame'], turn['image_sha256'], turn['tool'], turn['params'])
        state = player.race_scroll
        if driving and turn['race_screen'] == 'menu' and not was_enabled:
            assert not state.saw_car
            signature = sha256(state.previous_result).hexdigest() if state.previous_result else None
            expected = bool(events and signature and events[-1]['score_ink'] == signature)
            assert expected == state.retry_clearance
            events.append(dict(frame=obs.frame, score_ink=signature, photo=packet['image']))
            if expected:
                enabled_at = obs.frame
        else:
            assert was_enabled == state.retry_clearance
    assert len(turns) == 599 and bool(enabled_at) == player.race_scroll.retry_clearance
    return dict(replayed_controls=len(turns), card_decisions_before_or_at_switch=events, enabled_at=enabled_at)
