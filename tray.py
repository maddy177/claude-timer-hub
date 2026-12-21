import pystray
from PIL import Image, ImageDraw

import autostart


def make_icon_image():
    image = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
    draw = ImageDraw.Draw(image)
    draw.ellipse((4, 4, 60, 60), fill=(217, 119, 87, 255))
    draw.ellipse((22, 22, 42, 42), fill=(255, 255, 255, 255))
    return image


def start_tray(commands):
    def on_open(icon, item):
        commands.put("show")

    def on_quit(icon, item):
        commands.put("quit")

    def on_toggle_autostart(icon, item):
        if autostart.is_enabled():
            autostart.disable()
        else:
            autostart.enable()

    menu = pystray.Menu(
        pystray.MenuItem("Open", on_open, default=True),
        pystray.MenuItem(
            "Start with Windows",
            on_toggle_autostart,
            checked=lambda item: autostart.is_enabled(),
        ),
        pystray.MenuItem("Quit", on_quit),
    )

    icon = pystray.Icon("ClaudeTimerHub", make_icon_image(), "Claude Timer Hub", menu)
    icon.run_detached()
    return icon