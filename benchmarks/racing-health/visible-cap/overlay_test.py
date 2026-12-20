"""Cover clean car pictures with the orange pixels from two separate diagnostic frames."""
from collections import Counter, defaultdict
from statistics import mean


def challenge(agent, games, picture):
    refs = {t['frame']: t['image_sha256'] for t in games['diagnostic-course'][1]}
    stamps = []
    for frame in (60, 64):
        board = agent.track_image(picture(refs[frame]))
        colors = agent.race_colors(board)
        x, y, _ = agent.racing_car_under_orange(colors, agent.track_player(colors.car, colors.filled))
        box = (x-10, y-10, x+11, y+11)
        stamps.append((board.crop(box), colors.mixed.crop(box)))

    clean = []
    for host in ('mac-installed', 'linux-installed'):
        selected = defaultdict(list)
        for t in games[host][1]:
            if t.get('race_screen') != 'racing':
                continue
            board = agent.track_image(picture(t['image_sha256']))
            colors = agent.race_colors(board)
            car = agent.track_player(colors.car, colors.filled)
            if not car:
                continue
            x, y, fill = car
            if not (14 <= x < 242 and 14 <= y < 242 and 0 < fill < .98):
                continue
            box = (x-5, y-6, x+6, y+7)
            if colors.mixed.crop((x-8,y-8,x+9,y+9)).getbbox() or colors.car.crop(box).getextrema() != (255,255):
                continue
            rows = colors.filled.crop(box).tobytes()
            widths = [rows[r:r+11].count(255) for r in range(0,len(rows),11)]
            if set(widths) != {0,11} or widths != sorted(widths):
                continue
            key = (widths.count(0), t['race_line'])
            frames = selected[key]
            if len(frames) < 2 and (not frames or t['frame']-frames[-1] >= 80):
                frames.append(t['frame'])
                clean.append((board,car))

    assert clean
    counts = Counter()
    before, after = [], []
    for board, (x, y, target) in clean:
        for ink, mask in stamps:
            for dx, dy in ((0,0),(-2,0),(2,0),(0,-2)):
                sample = board.copy()
                sample.paste(ink, (x-10+dx, y-10+dy), mask)
                colors = agent.race_colors(sample)
                car = agent.track_player(colors.car, colors.filled)
                if not car:
                    counts['car_unreadable'] += 1
                    continue
                trial = agent.racing_car_under_orange(colors,car)
                old_error, new_error = abs(target-car[2]), abs(target-trial[2])
                before.append(old_error)
                after.append(new_error)
                counts['improved' if new_error < old_error else 'worsened' if new_error > old_error else 'unchanged'] += 1
                counts['exact_after'] += new_error < 1e-9
    return dict(clean_photos=len(clean), overlays=len(clean)*8, readable=len(before),
                car_unreadable=counts['car_unreadable'], improved=counts['improved'], worsened=counts['worsened'],
                unchanged=counts['unchanged'], exact_after=counts['exact_after'],
                mean_abs_error_points_installed=round(100*mean(before),2),
                mean_abs_error_points_candidate=round(100*mean(after),2))
