import ctypes
import os
import sys
import threading
import time
from ctypes import wintypes

import mss
from PIL import Image, ImageFilter
from PySide6.QtCore import (
    Property,
    QObject,
    QUrl,
    Signal,
    Slot,
    qInstallMessageHandler,
)
from PySide6.QtGui import QFont, QIcon, QImage
from PySide6.QtQml import QQmlApplicationEngine
from PySide6.QtQuick import QQuickImageProvider
from PySide6.QtWidgets import QApplication, QMessageBox, QSystemTrayIcon

import storage
import winstart
from account_model import AccountModel
from alerts import AlertCenter
from placement import Placement
from resources import resource_path
from single_instance import notify_running_instance, start_server
from trayicon import TrayIcon
from ui_settings import UiSettings

BLUR_RADIUS = 3
DOWNSCALE = 4
FPS = 60
SLOW_INTERVAL = 0.5
PAD = 80
WDA_EXCLUDEFROMCAPTURE = 0x11

user32 = ctypes.windll.user32
user32.GetWindowRect.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.RECT)]
user32.SetWindowDisplayAffinity.argtypes = [wintypes.HWND, wintypes.DWORD]
user32.IsWindowVisible.argtypes = [wintypes.HWND]

shell32 = ctypes.windll.shell32
shell32.SetCurrentProcessExplicitAppUserModelID.argtypes = [wintypes.LPCWSTR]

_log_file = None


def setup_logging():
    global _log_file
    if not getattr(sys, "frozen", False):
        return None

    log_path = storage.DATA_DIR / "widget.log"
    try:
        _log_file = open(log_path, "w", encoding="utf-8", buffering=1)
    except OSError:
        return None

    sys.stdout = _log_file
    sys.stderr = _log_file

    def handler(mode, context, message):
        print(message, flush=True)

    qInstallMessageHandler(handler)
    return log_path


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
        self.slow = False

    def run(self):
        with mss.MSS() as sct:
            while not self.stop_event.is_set():
                interval = SLOW_INTERVAL if self.slow else 1.0 / FPS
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
        if not user32.IsWindowVisible(self.hwnd):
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
    if not getattr(sys, "frozen", False):
        shell32.SetCurrentProcessExplicitAppUserModelID("ClaudeTimerHub.Dev")

    app = QApplication(sys.argv)
    app.setApplicationName("Claude Timer Hub")
    app.setQuitOnLastWindowClosed(False)

    if notify_running_instance():
        return

    log_path = setup_logging()

    icon_file = resource_path("icon.png")
    if icon_file.exists():
        app.setWindowIcon(QIcon(str(icon_file)))

    font = QFont()
    font.setFamilies(["Segoe UI Variable Text", "Segoe UI"])
    app.setFont(font)

    storage.migrate_legacy()
    winstart.refresh_if_enabled()

    tray_available = QSystemTrayIcon.isSystemTrayAvailable()
    start_minimized = "--minimized" in sys.argv

    engine = QQmlApplicationEngine()
    extra_qml = resource_path("qml")
    if extra_qml.is_dir():
        engine.addImportPath(str(extra_qml))

    provider = GlassProvider()
    bridge = GlassBridge(provider)
    engine.addImageProvider("glass", provider)

    account_model = AccountModel()
    ui_settings = UiSettings()
    alert_center = AlertCenter(account_model)
    account_model.accountReady.connect(alert_center.push)
    account_model.timerChanged.connect(alert_center.on_timer_changed)

    context = engine.rootContext()
    context.setContextProperty("glassFeed", bridge)
    context.setContextProperty("accountModel", account_model)
    context.setContextProperty("uiSettings", ui_settings)
    context.setContextProperty("alertCenter", alert_center)
    context.setContextProperty("startMinimized", start_minimized)
    context.setContextProperty("trayAvailable", tray_available)

    engine.load(QUrl.fromLocalFile(str(resource_path("Main.qml"))))
    engine.load(QUrl.fromLocalFile(str(resource_path("Alert.qml"))))

    roots = engine.rootObjects()
    if len(roots) < 2:
        if log_path is not None:
            QMessageBox.critical(
                None,
                "Claude Timer Hub",
                f"The widget couldn't start.\n\nDetails were written to:\n{log_path}",
            )
        sys.exit(1)
    main_window = roots[0]

    placement = Placement(main_window, ui_settings)

    tray = TrayIcon(app, main_window, alert_center, ui_settings)
    if tray_available:
        tray.show()
    server = start_server(tray.show_widget)

    if os.environ.get("GLASS_OFF") == "1":
        print("Glass capture disabled (GLASS_OFF=1).")
    else:
        hwnd = int(main_window.winId())
        if user32.SetWindowDisplayAffinity(hwnd, WDA_EXCLUDEFROMCAPTURE):
            worker = GlassWorker(hwnd, bridge)
            worker.slow = ui_settings.desktop
            ui_settings.desktopChanged.connect(
                lambda: setattr(worker, "slow", ui_settings.desktop)
            )
            worker.start()
            app.aboutToQuit.connect(worker.stop_event.set)
        else:
            print("Could not exclude the widget from screen capture (needs Windows 10 2004+).")
            print("Live glass is disabled to avoid a mirror effect.")

    app.aboutToQuit.connect(tray.hide)
    sys.exit(app.exec())


if __name__ == "__main__":
    main()