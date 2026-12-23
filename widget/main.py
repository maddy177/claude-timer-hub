import ctypes
import os
import sys
import threading
import time
from ctypes import wintypes
from pathlib import Path

import mss
from PIL import Image, ImageFilter
from PySide6.QtCore import Property, QObject, QUrl, Signal, Slot
from PySide6.QtGui import QFont, QGuiApplication, QImage
from PySide6.QtQml import QQmlApplicationEngine
from PySide6.QtQuick import QQuickImageProvider

import storage
from account_model import AccountModel, UiSettings

HERE = Path(__file__).resolve().parent

BLUR_RADIUS = 3
DOWNSCALE = 4
FPS = 60
PAD = 80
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
    frameReady = Signal(QImage, int, int, int, int)

    def __init__(self, provider):
        super().__init__()
        self._provider = provider
        self._frame = 0
        self._cap = (0, 0, 1, 1)
        self.pending = False
        self.frameReady.connect(self.apply)

    @Property(int, notify=frameChanged)
    def frame(self):
        return self._frame

    @Property(int, notify=frameChanged)
    def capX(self):
        return self._cap[0]

    @Property(int, notify=frameChanged)
    def capY(self):
        return self._cap[1]

    @Property(int, notify=frameChanged)
    def capW(self):
        return self._cap[2]

    @Property(int, notify=frameChanged)
    def capH(self):
        return self._cap[3]

    @Slot(QImage, int, int, int, int)
    def apply(self, image, left, top, width, height):
        self._provider.image = image
        self._cap = (left, top, width, height)
        self._frame += 1
        self.pending = False
        self.frameChanged.emit()


class GlassWorker(threading.Thread):
    def __init__(self, hwnd, bridge):
        super().__init__(daemon=True)
        self.hwnd = hwnd
        self.bridge = bridge
        self.stop_event = threading.Event()
        self.last_signature = None

    def run(self):
        interval = 1.0 / FPS
        with mss.MSS() as sct:
            while not self.stop_event.is_set():
                started = time.perf_counter()
                try:
                    self.capture_once(sct)
                except Exception as error:
                    print("glass capture error:", error)
                    self.stop_event.wait(0.5)
                spent = time.perf_counter() - started
                self.stop_event.wait(max(0.0, interval - spent))

    def capture_once(self, sct):
        if self.bridge.pending:
            return

        rect = wintypes.RECT()
        if not user32.GetWindowRect(self.hwnd, ctypes.byref(rect)):
            return
        if rect.left < -30000:
            return

        screen = sct.monitors[0]
        left = max(rect.left - PAD, screen["left"])
        top = max(rect.top - PAD, screen["top"])
        right = min(rect.right + PAD, screen["left"] + screen["width"])
        bottom = min(rect.bottom + PAD, screen["top"] + screen["height"])
        width = right - left
        height = bottom - top
        if width <= 0 or height <= 0:
            return

        shot = sct.grab({"left": left, "top": top, "width": width, "height": height})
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

        self.bridge.pending = True
        self.bridge.frameReady.emit(qimage, left, top, width, height)


def main():
    app = QGuiApplication(sys.argv)

    font = QFont()
    font.setFamilies(["Segoe UI Variable Text", "Segoe UI"])
    app.setFont(font)

    storage.migrate_legacy()

    engine = QQmlApplicationEngine()
    provider = GlassProvider()
    bridge = GlassBridge(provider)
    engine.addImageProvider("glass", provider)
    engine.rootContext().setContextProperty("glassFeed", bridge)

    account_model = AccountModel()
    ui_settings = UiSettings()
    engine.rootContext().setContextProperty("accountModel", account_model)
    engine.rootContext().setContextProperty("uiSettings", ui_settings)

    engine.load(QUrl.fromLocalFile(str(HERE / "Main.qml")))

    roots = engine.rootObjects()
    if not roots:
        sys.exit(1)

    if os.environ.get("GLASS_OFF") == "1":
        print("Glass capture disabled (GLASS_OFF=1).")
    else:
        hwnd = int(roots[0].winId())
        if user32.SetWindowDisplayAffinity(hwnd, WDA_EXCLUDEFROMCAPTURE):
            worker = GlassWorker(hwnd, bridge)
            worker.start()
            app.aboutToQuit.connect(worker.stop_event.set)
        else:
            print("Could not exclude the widget from screen capture (needs Windows 10 2004+).")
            print("Live glass is disabled to avoid a mirror effect.")

    sys.exit(app.exec())


if __name__ == "__main__":
    main()