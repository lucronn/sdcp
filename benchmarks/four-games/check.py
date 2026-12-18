"""Recalculate the four public practice measurements and check their original pictures."""
from collections import defaultdict
import csv
import gzip
from hashlib import sha256
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from road_pixels import track_image
from race_score import RaceScores, read_race_score


def integer(value):
    return int(value) if value != '' else None


def flight_score(rows):
    # One leg runs from the HUD opening until a menu, or until time expires.
    segments, hud, cards = [], [], []
    in_menu = False
    for row in rows:
        if row['scene'] == 'menu':
            in_menu = True
            if row['result_cash'] != '':
                cards.append((row['frame'],int(row['result_cash'])))
        elif row['cash'] != '' and row['ships'] != '':
            if in_menu:
                if hud:
                    segments.append((hud,cards))
                hud, cards, in_menu = [], [], False
            hud.append((row['frame'],int(row['cash']),int(row['ships'])))
    if hud:
        segments.append((hud,cards))
    amounts = []
    for hud,cards in segments:
        balances = [second[1] for first,second in zip(hud,hud[1:])
                    if 0 < second[0]-first[0] <= 16 and second[1] == first[1]]
        if (len(hud)<2 or any(row[1:] != (0,8) for row in hud[:2]) or hud[1][0]-hud[0][0]>16
                or not balances or balances!=sorted(balances)):
            return None
        peak = max(balances)
        if cards:
            frame,amount = cards[0]
            matches = hud[-1][1] == amount and 0 < frame-hud[-1][0] <= 16
            if (any(v!=amount for _,v in cards) or amount<peak
                    or not (len(cards)>=2 or amount==peak or matches)):
                return None
            peak = amount
        amounts.append(peak)
    return sum(amounts) if amounts else None


def cave_seconds(rows, pictures):
    longest, start, last = None, None, None
    for row in rows:
        if row['scene'] == 'battle':
            if last is None or row['frame'] != last+4:
                start = row['frame']
            last = row['frame']
            duration = (last-start)/20
            longest = duration if longest is None else max(longest,duration)
        else:
            last = None
    clocks = [p['observed']['duration_s'] for p in pictures if p['role']=='battle result'
              and p['observed'].get('duration_s') is not None]
    printed = max(clocks,default=None)
    if printed is not None and (longest is None or printed >= longest):
        return printed,False
    return longest,longest is not None


def main():
    report = json.loads((HERE/'results.json').read_text())
    inputs = defaultdict(list)
    with gzip.open(HERE/'readings.csv.gz','rt',newline='') as stream:
        for row in csv.DictReader(stream):
            row['frame'] = int(row['frame'])
            inputs[row['game']].append(row)
    games = {g['game'] for g in report['games']}
    assert set(inputs)==games=={'asteroid_capitalist','blarglike','cavebots','off_line'}
    for game in report['games']:
        name = game['game']
        rows = inputs[name]
        frames = [r['frame'] for r in rows]
        expected = set(range(4,round(game['seconds']*20),4))
        assert frames==sorted(set(frames)) and len(rows)==game['decisions'] and set(frames)<=expected
        assert sorted(expected-set(frames))==game['unobserved_frames']
        pictures=game['pictures']
        for p in pictures:
            assert p['frame'] in frames and p['image']=='pictures/'+p['sha256']+'.jpg'
            assert sha256((HERE/p['image']).read_bytes()).hexdigest()==p['sha256']
        if name=='off_line':
            tracker=RaceScores()
            for r in rows:
                tracker.observe(r['frame'],r['scene'],integer(r['score']))
            value=tracker.summary()['best_visible']
            if value is not None:
                p=next(p for p in pictures if p['role']=='peak')
                screen,read=read_race_score(track_image((HERE/p['image']).read_bytes()))
                assert tracker.peak==dict(frame=p['frame'],score=read,screen=screen)
        elif name=='blarglike':
            valid=[int(r['floor'])*int(r['nutrients']) for r in rows if r['score']!=''
                   and int(r['floor'])*int(r['nutrients'])==int(r['score'])]
            value=max(valid,default=None)
            if value is not None:
                observed=next(p for p in pictures if p['role']=='peak')['observed']
                assert observed['floor']*observed['nutrients']==observed['score']==value
            by_frame={r['frame']:r for r in rows}
            for end in game['details']['depletions']:
                p=next(p for p in pictures if p['role']=='depletion' and p['frame']==end['frame'])
                row=by_frame[end['frame']]
                assert p['observed']['battery']==int(row['battery'])==0
                assert p['observed']['floor']==int(row['floor'])==end['floor']
        elif name=='cavebots':
            value,bound=cave_seconds(rows,pictures)
            assert bound==game['lower_bound']
        else:
            value=flight_score(rows)
        assert value==game['value'], (name,value,game['value'])
        print(f"{name}: {value} {game['unit']}, {len(rows):,} decisions"
              + (' (observed lower bound)' if game['lower_bound'] else ''))
    recovered = HERE/'earlier-race'
    old = json.loads((recovered/'comparison.json').read_text())
    for name,kind,ref in (('peak','menu',old['peak']),('last-card','menu',old['last']['menu']),
                          ('last-hud','racing',old['last']['racing'])):
        photo = (recovered/(name+'.jpg')).read_bytes()
        assert sha256(photo).hexdigest()==ref['sha256']
        assert read_race_score(track_image(photo))==(kind,ref['score'])
    assert old['peak']['score']>max(row['score'] for row in old['last'].values())
    print(f"Archived race: recovered {old['peak']['score']} at {old['peak']['frame']/20:.1f} game seconds")


if __name__=='__main__':
    main()
