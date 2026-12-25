from PySide6.QtCore import QObject, Qt
from PySide6.QtGui import QAction, QColor, QIcon, QPainter, QPixmap, QWindow
from PySide6.QtWidgets import QMenu, QSystemTrayIcon

import winstart
from resources import resource_path


def make_icon():
    path = resource_path("icon.png")
    if path.exists():
        return QIcon(str(path))

    pixmap = QPixmap(64, 64)
    pixmap.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(QColor(217, 119, 87))
    painter.drawEllipse(4, 4, 56, 56)
    painter.setBrush(QColor(255, 255, 255))
    painter.drawEllipse(22, 22, 20, 20)
    painter.end()
    return QIcon(pixmap)


class TrayIcon(QObject):
    def __init__(self, app, window, alerts, settings):
        super().__init__()
        self._app = app
        self._window = window
        self._alerts = alerts
        self._settings = settings

        self._tray = QSystemTrayIcon(make_icon())
        self._tray.setToolTip("Claude Timer Hub")

        self._menu = QMenu()
        self._toggle = QAction("Hide widget", self._menu)
        self._desktop = QAction("Stick to desktop", self._menu)
        self._desktop.setCheckable(True)
        self._test = QAction("Test alert", self._menu)
        self._autostart = QAction("Start with Windows", self._menu)
        self._autostart.setCheckable(True)
        self._quit = QAction("Quit", self._menu)

        self._menu.addAction(self._toggle)
        self._menu.addAction(self._desktop)
        self._menu.addAction(self._test)
        self._menu.addSeparator()
        self._menu.addAction(self._autostart)
        self._menu.addSeparator()
        self._menu.addAction(self._quit)

        self._toggle.triggered.connect(lambda _checked=False: self.toggle_widget())
        self._desktop.triggered.connect(lambda _checked=False: self._settings.toggleDesktop())
        self._test.triggered.connect(lambda _checked=False: self._alerts.test())
        self._autostart.triggered.connect(self._on_autostart)
        self._quit.triggered.connect(lambda _checked=False: self._app.quit())
        self._menu.aboutToShow.connect(self._refresh)
        self._tray.activated.connect(self._on_activated)
        self._tray.setContextMenu(self._menu)

    def show(self):
        self._tray.show()

    def hide(self):
        self._tray.hide()

    def _is_shown(self):
        return (
            self._window.isVisible()
            and self._window.visibility() != QWindow.Visibility.Minimized
        )

    def show_widget(self):
        self._window.showNormal()
        self._window.raise_()
        self._window.requestActivate()

    def hide_widget(self):
        self._window.hide()

    def toggle_widget(self):
        if self._is_shown():
            self.hide_widget()
        else:
            self.show_widget()

    def _refresh(self):
        self._toggle.setText("Hide widget" if self._is_shown() else "Show widget")
        self._desktop.setChecked(self._settings.desktop)
        self._autostart.setChecked(winstart.is_enabled())

    def _on_autostart(self, checked):
        try:
            if checked:
                winstart.enable()
            else:
                winstart.disable()
        except OSError as error:
            print("Couldn't change the startup setting:", error)
            self._autostart.setChecked(winstart.is_enabled())

    def _on_activated(self, reason):
        if reason == QSystemTrayIcon.ActivationReason.Trigger:
            self.toggle_widget()