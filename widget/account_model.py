import re
import subprocess
from datetime import datetime, timedelta
from urllib.parse import urlparse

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
from timeparse import parse_ready_time

PALETTE = ["#FF8A65", "#4DD0C4", "#FFC857", "#8AB4FF", "#C792EA"]
DEFAULT_URL = "https://claude.ai"
PROFILE_PATTERN = re.compile(r"[A-Za-z0-9 _.\-]+")
COLOR_PATTERN = re.compile(r"#[0-9A-Fa-f]{6}")

_BASE = int(Qt.ItemDataRole.UserRole)
NAME_ROLE = _BASE + 1
INITIAL_ROLE = _BASE + 2
STATUS_ROLE = _BASE + 3
PROGRESS_ROLE = _BASE + 4
READY_ROLE = _BASE + 5
ACCENT_ROLE = _BASE + 6
ALL_ROLES = [NAME_ROLE, INITIAL_ROLE, STATUS_ROLE, PROGRESS_ROLE, READY_ROLE, ACCENT_ROLE]


def _compact(seconds):
    hours, rest = divmod(seconds, 3600)
    minutes, secs = divmod(rest, 60)
    if hours:
        return f"{hours}h {minutes:02d}m"
    return f"{minutes}m {secs:02d}s"


def initial_of(name):
    words = name.split()
    if not words:
        return "?"
    if len(words) > 1 and len(words[-1]) == 1:
        return words[-1].upper()
    return words[0][0].upper()


def _positive(value, default):
    try:
        number = float(value)
    except (TypeError, ValueError):
        return default
    return number if number > 0 else default


class AccountModel(QAbstractListModel):
    summaryChanged = Signal()
    accountReady = Signal(str, str, str)
    timerChanged = Signal(str)

    def __init__(self):
        super().__init__()
        self._config = storage.read_json(storage.CONFIG_FILE, {})
        if not isinstance(self._config, dict):
            self._config = {}
        self._accounts = [a for a in self._config.get("accounts", []) if isinstance(a, dict)]
        for i, account in enumerate(self._accounts):
            account.setdefault("color", PALETTE[i % len(PALETTE)])
        self._limit_hours = _positive(self._config.get("limit_hours"), 5)
        self._snooze_minutes = _positive(self._config.get("snooze_minutes"), 10)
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
            return initial_of(name)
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

    @Property("QVariantList", constant=True)
    def swatches(self):
        return PALETTE

    @Property(float, constant=True)
    def snoozeMinutes(self):
        return float(self._snooze_minutes)

    # ---- timer and launch actions ----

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
            account.get("url", DEFAULT_URL),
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

    # ---- used by the alert card (plain Python calls, not QML) ----

    def isReadyProfile(self, profile):
        row = self._row_of(profile)
        if row < 0:
            return False
        ready, _, _ = self._timing(self._entry(row))
        return ready

    def openProfile(self, profile):
        row = self._row_of(profile)
        if row >= 0:
            self.openAccount(row)

    def snoozeProfile(self, profile):
        row = self._row_of(profile)
        if row < 0:
            return
        now = datetime.now()
        self._set_timer(row, now, now + timedelta(minutes=self._snooze_minutes))

    # ---- account management (the form) ----

    @Slot(int, result="QVariantList")
    def chromeProfiles(self, exclude_row):
        used = {}
        for i, account in enumerate(self._accounts):
            if i != exclude_row:
                used[account.get("profile")] = account.get("name", "another account")

        result = []
        for item in storage.chrome_profiles():
            result.append({
                "folder": item["folder"],
                "title": item["title"],
                "subtitle": item["subtitle"],
                "usedBy": used.get(item["folder"], ""),
            })
        return result

    @Slot(int, result="QVariantMap")
    def accountInfo(self, row):
        if not 0 <= row < len(self._accounts):
            return {}
        account = self._accounts[row]
        return {
            "name": account.get("name", ""),
            "profile": account.get("profile", ""),
            "url": account.get("url", DEFAULT_URL),
            "color": account.get("color") or PALETTE[row % len(PALETTE)],
        }

    @Slot(result=str)
    def nextColor(self):
        used = {str(a.get("color", "")).lower() for a in self._accounts}
        for color in PALETTE:
            if color.lower() not in used:
                return color
        return PALETTE[len(self._accounts) % len(PALETTE)]

    @Slot(str, str, str, str, result=str)
    def addAccount(self, name, profile, url, color):
        account, error = self._clean(name, profile, url, color, -1)
        if error:
            return error

        row = len(self._accounts)
        self.beginInsertRows(QModelIndex(), row, row)
        self._accounts.append(account)
        self.endInsertRows()
        self._save_config()
        self._refresh_summary()
        return ""

    @Slot(int, str, str, str, str, result=str)
    def updateAccount(self, row, name, profile, url, color):
        if not 0 <= row < len(self._accounts):
            return "That account no longer exists"

        account, error = self._clean(name, profile, url, color, row)
        if error:
            return error

        old_profile = self._profile(row)
        self._accounts[row] = account

        if old_profile != account["profile"]:
            entry = self._state.pop(old_profile, None)
            if entry is not None:
                self._state[account["profile"]] = entry
            storage.write_json(storage.STATE_FILE, self._state)
            self.timerChanged.emit(old_profile)
            self.timerChanged.emit(account["profile"])

        index = self.index(row, 0)
        self.dataChanged.emit(index, index, ALL_ROLES)
        self._save_config()
        self._refresh_summary()
        return ""

    @Slot(int)
    def removeAccount(self, row):
        if not 0 <= row < len(self._accounts):
            return

        profile = self._profile(row)
        self.beginRemoveRows(QModelIndex(), row, row)
        del self._accounts[row]
        self.endRemoveRows()

        if self._state.pop(profile, None) is not None:
            storage.write_json(storage.STATE_FILE, self._state)
        self._save_config()
        self._refresh_summary()
        self.timerChanged.emit(profile)

    # ---- internals ----

    def _row_of(self, profile):
        for i, account in enumerate(self._accounts):
            if account.get("profile") == profile:
                return i
        return -1

    def _clean(self, name, profile, url, color, ignore_row):
        name = " ".join(name.split())
        if not name:
            return None, "Give it a name"
        if len(name) > 24:
            return None, "Name is too long (24 characters max)"

        profile = profile.strip()
        if not profile:
            return None, "Pick a Chrome profile"
        if (
            not PROFILE_PATTERN.fullmatch(profile)
            or ".." in profile
            or profile.startswith("-")
        ):
            return None, "That profile name isn't valid"
        for i, other in enumerate(self._accounts):
            if i != ignore_row and other.get("profile") == profile:
                return None, f"Already used by {other.get('name', 'another account')}"

        url = url.strip() or DEFAULT_URL
        if "://" not in url:
            url = "https://" + url
        parsed = urlparse(url)
        if parsed.scheme != "https" or not parsed.netloc or " " in url:
            return None, "Use a valid https:// link"

        if not COLOR_PATTERN.fullmatch(color):
            color = PALETTE[0]

        return {"name": name, "profile": profile, "url": url, "color": color}, ""

    def _save_config(self):
        self._config["accounts"] = self._accounts
        storage.write_json(storage.CONFIG_FILE, self._config)

    def _profile(self, row):
        return self._accounts[row].get("profile", "Default")

    def _entry(self, row):
        return self._state.get(self._profile(row))

    def _timing(self, entry):
        if entry is None:
            return True, 0, 1.0
        try:
            ready_at = datetime.fromisoformat(entry["ready_at"])
        except (KeyError, ValueError):
            return True, 0, 1.0

        remaining = int((ready_at - datetime.now()).total_seconds())
        if remaining <= 0:
            return True, 0, 1.0

        # The ring is measured against one fixed window (limit_hours), so the
        # same time remaining always draws the same ring, however the timer
        # was created or edited.
        window = self._limit_hours * 3600
        progress = 1 - remaining / window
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
        self.timerChanged.emit(self._profile(row))

    def _tick(self):
        if not self._accounts:
            return
        self._check_ready()
        first = self.index(0, 0)
        last = self.index(len(self._accounts) - 1, 0)
        self.dataChanged.emit(first, last, [STATUS_ROLE, PROGRESS_ROLE, READY_ROLE])
        self._refresh_summary()

    def _check_ready(self):
        newly_ready = []
        for row in range(len(self._accounts)):
            entry = self._entry(row)
            if entry is None or entry.get("notified"):
                continue
            ready, _, _ = self._timing(entry)
            if ready:
                entry["notified"] = True
                account = self._accounts[row]
                newly_ready.append((
                    account.get("name", account.get("profile", "Account")),
                    self._profile(row),
                    account.get("color") or PALETTE[row % len(PALETTE)],
                ))

        if newly_ready:
            storage.write_json(storage.STATE_FILE, self._state)
            for name, profile, color in newly_ready:
                self.accountReady.emit(name, profile, color)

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
        except (AttributeError, TypeError, ValueError):
            x, y = 80, 120

        screens = QGuiApplication.primaryScreen().virtualGeometry()
        if not screens.contains(x + 20, y + 20):
            x, y = 80, 120

        self._x = x
        self._y = y
        self._collapsed = bool(data.get("collapsed", False)) if isinstance(data, dict) else False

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