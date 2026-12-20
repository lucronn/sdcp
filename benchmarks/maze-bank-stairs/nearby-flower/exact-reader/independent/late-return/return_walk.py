class BatteryReturn:
    """Remember an abandoned refill while three accepted, empty walks play out."""

    def __init__(self):
        self.battery = None
        self.walks = 0
        self.pending = None

    def clear(self):
        self.battery = None
        self.walks = 0
        self.pending = None

    def observe(self, frame, cadence, receipt, cells, hud):
        if self.battery is None:
            return
        expected_tool = 'press_key' if self.pending is not None and self.frame == self.issued else 'skip'
        if (cadence != self.cadence or frame != self.frame + self.cadence
                or receipt.get('ok') is not True or receipt.get('frame') != frame
                or receipt.get('tool') != expected_tool
                or any(receipt.get(k) for k in ('error', 'dropped', 'replaced', 'notice'))
                or hud.get('floor') != self.floor or hud.get('nutrients') != self.food
                or hud.get('score') != self.floor * self.food or cells.count('@') != 1
                or ''.join(cells).translate(DUNGEON_STATIC) != self.terrain):
            self.clear()
            return
        self.frame = frame
        position, charge = cells.index('@'), hud.get('battery')
        if self.pending is not None and (position, charge) == (self.pending, self.charge - 1):
            self.position, self.charge = position, charge
            self.walks += 1
            self.pending = None
        elif (position, charge) != (self.position, self.charge) or frame - self.issued > 3 * cadence:
            self.clear()

    def choose(self, frame, cadence, cells, hud, key):
        charge = hud.get('battery')
        if (key not in DUNGEON_KEYS or type(charge) is not int or not 1 <= charge <= 12
                or type(frame) is not int or type(cadence) is not int or cadence <= 0
                or type(hud.get('floor')) is not int or type(hud.get('nutrients')) is not int
                or hud.get('score') != hud['floor'] * hud['nutrients']
                or len(cells) != 600 or cells.count('@') != 1 or cells.count('>') != 1
                or any(c not in '#.@fb>' for c in cells) or self.pending is not None):
            self.clear()
            return key
        player, stairs = cells.index('@'), cells.index('>')
        ground = list(cells)
        ground[stairs] = '#'
        paths = dungeon_routes(ground, player)
        batteries = tuple(i for i, c in enumerate(cells) if c == 'b')
        if self.battery is None:
            nearby = [(paths[b][0], b) for b in batteries if b in paths and paths[b][0] <= min(4, charge)]
            if not nearby:
                return key
            distance, battery = min(nearby)
        else:
            battery = self.battery
            if battery not in paths or paths[battery][0] > charge:
                self.clear()
                return key
            distance = paths[battery][0]
        walls = bytes(c == '#' for c in cells)
        if len(batteries) > 5 or dungeon_charge_plan(walls, batteries, player, stairs, charge)[0] >= 0:
            self.clear()
            return key
        if self.walks >= 3:
            key = paths[battery][1]
        moves = dungeon_passages(walls)[player]
        destination = next((tile for tile, arrow in moves if arrow == key), None)
        if destination is None or destination == stairs:
            self.clear()
            return key
        if self.battery is None:
            from_battery = dungeon_routes(ground, battery)
            if destination == battery or from_battery[destination][0] <= distance:
                return key
            self.terrain = ''.join(cells).translate(DUNGEON_STATIC)
            self.battery, self.floor, self.food = battery, hud['floor'], hud['nutrients']
            self.cadence = cadence
        self.position, self.charge = player, charge
        self.pending, self.issued, self.frame = destination, frame, frame
        return key
