"""Exercise the candidate on four organizer frames and deliberately incomplete masks."""
from PIL import Image, ImageDraw


def check(agent, picture):
    def sample(frame):
        board = agent.track_image(picture(frame))
        colors = agent.race_colors(board)
        car = agent.track_player(colors.car, colors.filled)
        return colors, car, agent.racing_car_under_orange(colors, car)

    full, car, fitted = sample(56)
    assert car == fitted and fitted[2] == 1
    colors, raw, fitted = sample(60)
    assert raw[:2] == (127, 218) and fitted == (128, 220, 12 / 13)
    colors, raw, fitted = sample(64)
    after, bare, clear = sample(68)
    assert fitted == (128, 202, 8 / 13) and raw[2] == 27 / 143
    assert bare == clear and clear[2] == fitted[2]
    assert agent.racing_car_under_orange(colors, None) is None
    assert agent.racing_car_under_orange(colors, (*raw[:2], 1)) == (*raw[:2], 1)
    assert agent.racing_car_under_orange(colors._replace(hazards=Image.new('L', colors.car.size)), raw) == raw
    assert agent.racing_car_under_orange(colors._replace(car=colors.filled), raw) == raw
    fill = colors.filled.copy()
    ImageDraw.Draw(fill).rectangle((131, 201, 135, 202), fill=0)
    assert agent.racing_car_under_orange(colors._replace(filled=fill), raw) == raw
    cap = colors.car.copy()
    ImageDraw.Draw(cap).rectangle((119, 197, 139, 197), fill=0)
    assert agent.racing_car_under_orange(colors._replace(car=cap), raw) == raw
    scroll = agent.RaceScroll()
    assert not scroll.confirm_full_health(fitted, 64, 4)
    assert not scroll.confirm_full_health(fitted, 68, 4)
