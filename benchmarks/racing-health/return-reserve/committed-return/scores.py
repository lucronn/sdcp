"""Read all eighteen native race scorecards and apply the preregistered transfer criteria."""
import argparse
from hashlib import sha256
from pathlib import Path
import sys
from PIL import Image, ImageDraw, ImageFont

from triplets import HERE,ROLES,ORDERS,COURSES
sys.path.insert(0,str(HERE.parent))
from assess import across_lives,steering
from card_sheet import sheet
from race_scorecards import audited_roads, cards
from pair import read,save


def best_pictures(root, rows, destination):
    """Display the actual pixels supporting each of the eighteen best-life scores."""
    sheet = Image.new('RGB', (920, 575), '#f7f4e8')
    draw = ImageDraw.Draw(sheet)
    heading = ImageFont.load_default(size=26)
    label = ImageFont.load_default(size=19)
    draw.text((22, 15), 'Best score in one life', font=heading, fill='#192723')
    columns = (196, 434, 672)
    for x, title in zip(columns, ('Released driver', 'Returning only', 'All other turns'), strict=True):
        draw.text((x, 65), title, font=label, fill='#192723')
    for index, (road, entrants) in enumerate(rows.items()):
        y = 110 + index * 77
        name = 'Standard' if road == 'stock' else 'Road ' + road.upper()
        if road in ('w', 'x'):
            name += ' (new)'
        draw.text((22, y + 10), name, font=label, fill='#192723')
        for x, role in zip(columns, ROLES, strict=True):
            race = root / road / (road + '-' + role)
            row = entrants[role]
            peak = read(race / 'practice.json')['racing_peak_picture']
            if peak['score'] == row['best']:
                path = race / peak['image']
                assert sha256(path.read_bytes()).hexdigest() == peak['sha256']
                with Image.open(path) as camera:
                    photo = camera.convert('RGB').crop((70, 74, 184, 120))
            else:
                finish = row['cards'].index(row['best'])
                photo = cards(race)[finish][1]
            sheet.paste(photo, (x, y))
    sheet.save(destination)


def compare(root,players):
    sys.path[:0]=[str(players/'release'),str(players/'kit')]
    from agent import track_image
    from race_score import read_race_score
    rows=audited_roads(root,read(HERE/'card-labels.json'),HERE,COURSES,roles=ROLES)
    old=read(HERE.parent.parent/'last-clear-turn/results.json')['roads']
    seen={r['release']['layout'] for r in old.values()}
    earlier=read(HERE.parent.parent/'refill-value/results.json')['roads']
    seen.update(r['release']['layout'] for r in earlier.values())
    paths={}
    for name,road in rows.items():
        host=read(root/name/'host.json')
        assert host['order']==list(ORDERS[name])
        if name in ('w','x'):
            assert road['release']['layout'] not in seen
        else:
            assert road['release']['layout']==old[name]['release']['layout']
        paths[name]={}
        for role,row in road.items():
            folder=root/name/(name+'-'+role)
            row['all_lives']=across_lives(folder,row['cards'],track_image,read_race_score)
            row['first_life']=row['cards'][0] if row['cards'] else row['all_lives']['final_score']
            if role!='release':
                paths[name][role]=steering(root/name/(name+'-release'),folder)
    assert len({r['release']['layout'] for r in rows.values()})==len(rows)
    totals={}
    for group,names in [('known_safety',('f','stock')),('fresh',('w','x')),('all',tuple(COURSES))]:
        totals[group]={}
        for role in ROLES:
            races=[rows[n][role] for n in names]
            points=[r['all_lives']['total'] for r in races]
            totals[group][role]={key:sum(r[key] for r in races) for key in ('best','crashes','controls','missing')}
            totals[group][role]['across_lives']=sum(points) if None not in points else None
    checks={}
    for role in ('returning','other'):
        fresh=totals['fresh'];known=totals['known_safety']
        checks[role]=dict(clocks=all(r[k]['complete'] for r in rows.values() for k in ('release',role)),
            s_crash_free=rows['s'][role]['crashes']==0,s_points=rows['s'][role]['best']>=rows['s']['release']['best'],
            t_crash_free=rows['t'][role]['crashes']==0,t_gain=rows['t'][role]['best']>rows['t']['release']['best'],
            known_no_crashes=known[role]['crashes']==0,known_points=known[role]['best']>=known['release']['best'],
            fresh_crashes=fresh[role]['crashes']<=fresh['release']['crashes'],fresh_points=fresh[role]['best']>=fresh['release']['best'])
    return dict(roads=rows,totals=totals,paths=paths,checks=checks,
                qualified=[r for r,criteria in checks.items() if all(criteria.values())])


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('root',type=Path);p.add_argument('players',type=Path)
    p.add_argument('--cards',action='store_true');p.add_argument('--check',action='store_true');a=p.parse_args()
    root=a.root.resolve()
    if a.cards:
        sheet(root,HERE/'scorecards.png',races=[(n,r,root/n/(n+'-'+r)) for n in COURSES for r in ROLES])
    else:
        data=compare(root,a.players.resolve())
        if a.check:assert data==read(HERE/'results.json')
        else:
            best_pictures(root,data['roads'],HERE/'best-scores.png')
            save(HERE/'results.json',data)
        print(data['checks'],data['qualified'])
