import ctypes
from ctypes import wintypes

from PySide6.QtCore import QObject, QTimer

user32 = ctypes.windll.user32

WNDENUMPROC = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)

user32.SetWindowPos.argtypes = [
    wintypes.HWND,
    wintypes.HWND,
    ctypes.c_int,
    ctypes.c_int,
    ctypes.c_int,
    ctypes.c_int,
    wintypes.UINT,
]
user32.SetWindowPos.restype = wintypes.BOOL
user32.GetWindow.argtypes = [wintypes.HWND, wintypes.UINT]
user32.GetWindow.restype = wintypes.HWND
user32.GetForegroundWindow.restype = wintypes.HWND
user32.IsIconic.argtypes = [wintypes.HWND]
user32.IsWindowVisible.argtypes = [wintypes.HWND]
user32.ShowWindow.argtypes = [wintypes.HWND, ctypes.c_int]
user32.FindWindowExW.argtypes = [
    wintypes.HWND,
    wintypes.HWND,
    wintypes.LPCWSTR,
    wintypes.LPCWSTR,
]
user32.FindWindowExW.restype = wintypes.HWND
user32.EnumWindows.argtypes = [WNDENUMPROC, wintypes.LPARAM]
user32.GetWindowLongW.argtypes = [wintypes.HWND, ctypes.c_int]
user32.GetWindowLongW.restype = ctypes.c_long

HWND_BOTTOM = wintypes.HWND(1)
HWND_TOPMOST = wintypes.HWND(-1)
HWND_NOTOPMOST = wintypes.HWND(-2)

SWP_NOSIZE = 0x0001
SWP_NOMOVE = 0x0002
SWP_NOACTIVATE = 0x0010
SWP_FLAGS = SWP_NOSIZE | SWP_NOMOVE | SWP_NOACTIVATE

GW_HWNDPREV = 3
GWL_EXSTYLE = -20
WS_EX_TOPMOST = 0x00000008
SW_SHOWNOACTIVATE = 4


def _desktop_host():
    found = []

    def callback(hwnd, _lparam):
        if user32.FindWindowExW(hwnd, None, "SHELLDLL_DefView", None):
            found.append(hwnd)
            return False
        return True

    user32.EnumWindows(WNDENUMPROC(callback), 0)
    return found[0] if found else None


def _is_topmost(hwnd):
    return bool(user32.GetWindowLongW(hwnd, GWL_EXSTYLE) & WS_EX_TOPMOST)


class Placement(QObject):
    def __init__(self, window, settings):
        super().__init__()
        self._hwnd = int(window.winId())
        self._settings = settings
        settings.desktopChanged.connect(self.apply)

        self._timer = QTimer(self)
        self._timer.setInterval(700)
        self._timer.timeout.connect(self._tick)
        self._timer.start()

        self.apply()

    def apply(self):
        if self._settings.desktop:
            self._place(HWND_NOTOPMOST)
            self._sink_to_desktop()
        else:
            self._place(HWND_TOPMOST)

    def _place(self, insert_after):
        user32.SetWindowPos(self._hwnd, insert_after, 0, 0, 0, 0, SWP_FLAGS)

    def _sink_to_desktop(self):
        host = _desktop_host()
        if host is None:
            self._place(HWND_BOTTOM)
            return

        above = user32.GetWindow(host, GW_HWNDPREV)
        if above == self._hwnd:
            return
        if not above or _is_topmost(above):
            self._place(HWND_NOTOPMOST)
            return
        self._place(above)

    def _tick(self):
        hwnd = self._hwnd
        if not user32.IsWindowVisible(hwnd):
            return

        if self._settings.desktop:
            if user32.IsIconic(hwnd):
                user32.ShowWindow(hwnd, SW_SHOWNOACTIVATE)
            if user32.GetForegroundWindow() != hwnd:
                self._sink_to_desktop()
        elif not _is_topmost(hwnd):
            self._place(HWND_TOPMOST)