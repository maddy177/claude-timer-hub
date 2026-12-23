import subprocess
import sys
import winsound
from datetime import datetime, timedelta
from pathlib import Path

from PySide6.QtCore import (
    Property,
    QAbstractListModel,
    QModelIndex,
    QObject,
    Qt,
    QTimer,
    Signal,
    Slot,
)
from PySide6.QtGui import QGuiApplication

import storage

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.append(str(ROOT))
from timeparse import parse_ready_time  # noqa: E402

PALETTE = ["#FF8A65", "#4DD0C4", "#FFC857", "#8AB4FF", "#C792EA"]

_BASE = int(Qt.ItemDataRole.UserRole)
NAME_ROLE = _BASE + 1
INITIAL_ROLE = _BASE + 2
STATUS_ROLE = _BASE + 3
PROGRESS_ROLE = _BASE + 4
READY_ROLE = _BASE + 5
ACCENT_ROLE = _BASE + 6


def _compact(seconds):
    hours, rest = divmod(seconds, 3600)
    minutes, secs = divmod(rest, 60)
    if hours:
        return f"{hours}h {minutes:02d}m"
    return f"{minutes}m {secs:02d}s"


def _initial(name):
    words = name.split()
    if not words:
        return "?"
    if len(words) > 1 and len(words[-1]) == 1:
        return words[-1].upper()
    return words[0][0].upper()


class AccountModel(QAbstractListModel):
    summaryChanged = Signal()

    def __init__(self):
        super().__init__()
        self._config = storage.read_json(storage.CONFIG_FILE, {})
        self._accounts = list(self._config.get("accounts", []))
        self._limit_hours = self._config.get("limit_hours", 5)
        self._state = storage.read_json(storage.STATE_FILE, {})
        self._summary_label = ""
        self._summary_value = ""
        self._refresh_summary()

        self._timer = QTimer(self)
        self._timer.setInterval(1000)
        self._timer.timeout.connect(self._tick)
        self._timer.start()

    # ---- what QML asks the model ----

    def rowCount(self, parent=QModelIndex()):
        return len(self._accounts)

    def roleNames(self):
        return {
            NAME_ROLE: b"name",
            INITIAL_ROLE: b"initial",
            STATUS_ROLE: b"status",
            PROGRESS_ROLE: b"progress",
            READY_ROLE: b"ready",
            ACCENT_ROLE: b"accent",
        }

    def data(self, index, role=Qt.ItemDataRole.DisplayRole):
        row = index.row()
        if not index.isValid() or not 0 <= row < len(self._accounts):
            return None

        account = self._accounts[row]
        name = account.get("name", account.get("profile", "Account"))
        ready, remaining, progress = self._timing(self._entry(row))

        if role == NAME_ROLE:
            return name
        if role == INITIAL_ROLE:
            return _initial(name)
        if role == STATUS_ROLE:
            return "Ready" if ready else "Ready in " + _compact(remaining)
        if role == PROGRESS_ROLE:
            return progress
        if role == READY_ROLE:
            return ready
        if role == ACCENT_ROLE:
            return account.get("color") or PALETTE[row % len(PALETTE)]
        return None

    @Property(str, notify=summaryChanged)
    def summaryLabel(self):
        return self._summary_label

    @Property(str, notify=summaryChanged)
    def summaryValue(self):
        return self._summary_value

    # ---- actions QML can call ----

    @Slot(int)
    def openAccount(self, row):
        if not 0 <= row < len(self._accounts):
            return
        account = self._accounts[row]
        chrome = storage.find_chrome(self._config)
        if chrome is None:
            print("Chrome not found. Set 'chrome_path' in config.json.")
            return
        subprocess.Popen([
            chrome,
            f"--profile-directory={account.get('profile', 'Default')}",
            account.get("url", "https://claude.ai"),
        ])

    @Slot(int)
    def limitHit(self, row):
        if not 0 <= row < len(self._accounts):
            return
        now = datetime.now()
        self._set_timer(row, now, now + timedelta(hours=self._limit_hours))

    @Slot(int, str, result=str)
    def editTimer(self, row, text):
        if not 0 <= row < len(self._accounts):
            return ""

        if text.strip().lower() in ("clear", "ready"):
            self._state.pop(self._profile(row), None)
            self._save_state_and_refresh(row)
            return ""

        ready_at = parse_ready_time(text)
        if ready_at is None:
            return "Try 2h 30m, 90m or 3:30pm"

        previous = self._entry(row)
        hit_at = datetime.now()
        if previous and "hit_at" in previous:
            try:
                hit_at = datetime.fromisoformat(previous["hit_at"])
            except ValueError:
                pass
        self._set_timer(row, hit_at, ready_at)
        return ""

    # ---- internals ----

    def _profile(self, row):
        return self._accounts[row].get("profile", "Default")

    def _entry(self, row):
        return self._state.get(self._profile(row))

    def _timing(self, entry):
        if entry is None:
            return True, 0, 1.0
        try:
            ready_at = datetime.fromisoformat(entry["ready_at"])
            hit_at = datetime.fromisoformat(entry["hit_at"])
        except (KeyError, ValueError):
            return True, 0, 1.0

        remaining = int((ready_at - datetime.now()).total_seconds())
        if remaining <= 0:
            return True, 0, 1.0

        total = (ready_at - hit_at).total_seconds()
        progress = 1 - remaining / total if total > 0 else 1.0
        return False, remaining, max(0.0, min(1.0, progress))

    def _set_timer(self, row, hit_at, ready_at):
        self._state[self._profile(row)] = {
            "hit_at": hit_at.isoformat(),
            "ready_at": ready_at.isoformat(),
            "notified": False,
        }
        self._save_state_and_refresh(row)

    def _save_state_and_refresh(self, row):
        storage.write_json(storage.STATE_FILE, self._state)
        index = self.index(row, 0)
        self.dataChanged.emit(index, index, [STATUS_ROLE, PROGRESS_ROLE, READY_ROLE])
        self._refresh_summary()

    def _tick(self):
        if not self._accounts:
            return
        self._check_ready()
        first = self.index(0, 0)
        last = self.index(len(self._accounts) - 1, 0)
        self.dataChanged.emit(first, last, [STATUS_ROLE, PROGRESS_ROLE, READY_ROLE])
        self._refresh_summary()

    def _check_ready(self):
        changed = False
        for row in range(len(self._accounts)):
            entry = self._entry(row)
            if entry is None or entry.get("notified"):
                continue
            ready, _, _ = self._timing(entry)
            if ready:
                entry["notified"] = True
                changed = True
                winsound.MessageBeep()
        if changed:
            storage.write_json(storage.STATE_FILE, self._state)

    def _refresh_summary(self):
        waiting = []
        for row in range(len(self._accounts)):
            ready, remaining, _ = self._timing(self._entry(row))
            if not ready:
                waiting.append(remaining)

        if waiting:
            label, value = "NEXT READY", _compact(min(waiting))
        elif self._accounts:
            label, value = "STATUS", "All ready"
        else:
            label, value = "STATUS", "No accounts"

        if (label, value) != (self._summary_label, self._summary_value):
            self._summary_label, self._summary_value = label, value
            self.summaryChanged.emit()


class UiSettings(QObject):
    def __init__(self):
        super().__init__()
        data = storage.read_json(storage.UI_FILE, {})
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
        self._collapsed = bool(data.get("collapsed", False))

    @Property(int, constant=True)
    def startX(self):
        return self._x

    @Property(int, constant=True)
    def startY(self):
        return self._y

    @Property(bool, constant=True)
    def startCollapsed(self):
        return self._collapsed

    @Slot(int, int, bool)
    def save(self, x, y, collapsed):
        storage.write_json(storage.UI_FILE, {"x": x, "y": y, "collapsed": collapsed})