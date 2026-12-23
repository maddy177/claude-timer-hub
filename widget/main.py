import ctypes
import sys
from ctypes import wintypes
from pathlib import Path

import mss
from PIL import Image, ImageFilter
from PySide6.QtCore import Property, QObject, QTimer, QUrl, Signal
from PySide6.QtGui import QFont, QGuiApplication, QImage
from PySide6.QtQml import QQmlApplicationEngine
from PySide6.QtQuick import QQuickImageProvider

HERE = Path(__file__).resolve().parent

BLUR_RADIUS = 3
DOWNSCALE = 4
FPS = 120
WDA_EXCLUDEFROMCAPTURE = 0x11

user32 = ctypes.windll.user32
user32.GetWindowRect.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.RECT)]
user32.SetWindowDisplayAffinity.argtypes = [wintypes.HWND, wintypes.DWORD]


class GlassProvider(QQuickImageProvider):
    def __init__(self):
        super().__init__(QQuickImageProvider.ImageType.Image)
        self.image = QImage(1, 1, QImage.Format.Format_RGB888)
        self.image.fill(0)

    def requestImage(self, id, size, requested_size):
        return self.image


class GlassBridge(QObject):
    frameChanged = Signal()

    def __init__(self):
        super().__init__()
        self._frame = 0

    @Property(int, notify=frameChanged)
    def frame(self):
        return self._frame

    def bump(self):
        self._frame += 1
        self.frameChanged.emit()


class Glass:
    def __init__(self, window, provider, bridge):
        self.window = window
        self.provider = provider
        self.bridge = bridge
        self.hwnd = int(window.winId())
        self.sct = mss.mss()
        self.last_signature = None

        ok = user32.SetWindowDisplayAffinity(self.hwnd, WDA_EXCLUDEFROMCAPTURE)
        if not ok:
            print("Could not exclude the widget from screen capture (needs Windows 10 2004+).")
            print("Live glass is disabled to avoid a mirror effect.")
            return

        self.timer = QTimer()
        self.timer.setInterval(1000 // FPS)
        self.timer.timeout.connect(self.update)
        self.timer.start()

    def update(self):
        if not self.window.isVisible():
            return

        rect = wintypes.RECT()
        if not user32.GetWindowRect(self.hwnd, ctypes.byref(rect)):
            return
        width = rect.right - rect.left
        height = rect.bottom - rect.top
        if width <= 0 or height <= 0:
            return

        shot = self.sct.grab(
            {"left": rect.left, "top": rect.top, "width": width, "height": height}
        )
        image = Image.frombytes("RGB", shot.size, shot.bgra, "raw", "BGRX")
        small = image.reduce(DOWNSCALE)

        signature = (small.size, small.tobytes())
        if signature == self.last_signature:
            return
        self.last_signature = signature

        blurred = small.filter(ImageFilter.GaussianBlur(BLUR_RADIUS))
        blur_w, blur_h = blurred.size
        qimage = QImage(
            blurred.tobytes(), blur_w, blur_h, blur_w * 3, QImage.Format.Format_RGB888
        ).copy()

        self.provider.image = qimage
        self.bridge.bump()


def main():
    app = QGuiApplication(sys.argv)

    font = QFont()
    font.setFamilies(["Segoe UI Variable Text", "Segoe UI"])
    app.setFont(font)

    engine = QQmlApplicationEngine()
    provider = GlassProvider()
    bridge = GlassBridge()
    engine.addImageProvider("glass", provider)
    engine.rootContext().setContextProperty("glassFeed", bridge)
    engine.load(QUrl.fromLocalFile(str(HERE / "Main.qml")))

    roots = engine.rootObjects()
    if not roots:
        sys.exit(1)

    glass = Glass(roots[0], provider, bridge)
    sys.exit(app.exec())


if __name__ == "__main__":
    main()