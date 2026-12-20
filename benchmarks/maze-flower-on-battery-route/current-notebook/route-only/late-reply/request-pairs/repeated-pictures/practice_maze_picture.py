"""Read each distinct consecutive maze picture once in the practice evidence worker."""


class MazePictureReader:
    def __init__(self, readings=None):
        self.readings = readings
        self.previous = None

    def read(self, jpeg):
        cacheable = (type(jpeg) is bytes and len(jpeg) <= 4 * 1024 * 1024
                     and jpeg.startswith(b"\xff\xd8"))
        if cacheable and self.previous is not None and jpeg == self.previous[0]:
            return self.previous[1]

        # A failed decode can already have changed the scene reader's terrain view.
        self.previous = None
        from dungeon_movement import pictured_hud

        hud = pictured_hud(jpeg)
        scene = None
        if self.readings is not None:
            from agent import dungeon_scene
            self.readings.terrain_view = None
            scene = dungeon_scene(jpeg, self.readings)
        result = hud, scene
        if cacheable:
            self.previous = jpeg, result
        return result

