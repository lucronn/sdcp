"""Extra negative controls for the same real ten-request Snake prefix."""
def extra():
    for name,brief in (
        ("camera-arrows","Move the camera with the arrow keys. Turn the moving chain."),
        ("negated-wasd","Never steer with WASD."),
        ("menu-wasd","Use WASD to move the menu cursor. The chain keeps moving."),
        ("conflict-arrows","Turn using right=b, up=m, down=c. Move the camera with the arrow keys."),
    ):
        yield name,brief,None
