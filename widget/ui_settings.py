from PySide6.QtCore import Property, QObject, Signal, Slot
from PySide6.QtGui import QGuiApplication

import storage


class UiSettings(QObject):
    desktopChanged = Signal()

    def __init__(self):
        super().__init__()
        data = storage.read_json(storage.UI_FILE, {})
        if not isinstance(data, dict):
            data = {}

        try:
            x = int(data.get("x", 80))
            y = int(data.get("y", 120))
        except (TypeError, ValueError):
            x, y = 80, 120

        screens = QGuiApplication.primaryScreen().virtualGeometry()
        if not screens.contains(x + 20, y + 20):
            x, y = 80, 120

        self._x = x
        self._y = y
        self._desktop = bool(data.get("desktop", False))

    @Property(int, constant=True)
    def startX(self):
        return self._x

    @Property(int, constant=True)
    def startY(self):
        return self._y

    @Property(bool, notify=desktopChanged)
    def desktop(self):
        return self._desktop

    @Slot()
    def toggleDesktop(self):
        self._desktop = not self._desktop
        self._write()
        self.desktopChanged.emit()

    @Slot(int, int)
    def save(self, x, y):
        self._x = x
        self._y = y
        self._write()

    def _write(self):
        storage.write_json(
            storage.UI_FILE,
            {"x": self._x, "y": self._y, "desktop": self._desktop},
        )