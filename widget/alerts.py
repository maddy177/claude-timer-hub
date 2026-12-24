import winsound

from PySide6.QtCore import Property, QObject, QTimer, Signal, Slot

from account_model import PALETTE, initial_of

REPEAT_SECONDS = 90
TEST_PROFILE = "__test__"


def play_chime():
    try:
        winsound.PlaySound("SystemNotification", winsound.SND_ALIAS | winsound.SND_ASYNC)
    except RuntimeError:
        winsound.MessageBeep()


class AlertCenter(QObject):
    changed = Signal()

    def __init__(self, model):
        super().__init__()
        self._model = model
        self._queue = []
        self._last = None

        self._repeat = QTimer(self)
        self._repeat.setInterval(max(1, REPEAT_SECONDS) * 1000)
        self._repeat.timeout.connect(play_chime)

    # ---- what the alert card shows ----

    def _display(self):
        return self._queue[0] if self._queue else self._last

    @Property(bool, notify=changed)
    def active(self):
        return bool(self._queue)

    @Property(str, notify=changed)
    def title(self):
        shown = self._display()
        return f"{shown['name']} is ready" if shown else ""

    @Property(str, notify=changed)
    def accent(self):
        shown = self._display()
        return shown["color"] if shown else PALETTE[0]

    @Property(str, notify=changed)
    def initial(self):
        shown = self._display()
        return initial_of(shown["name"]) if shown else ""

    @Property(int, notify=changed)
    def more(self):
        return max(0, len(self._queue) - 1)

    @Property(str, notify=changed)
    def snoozeLabel(self):
        return f"Snooze {self._model.snoozeMinutes:g} min"

    # ---- coming in ----

    @Slot(str, str, str)
    def push(self, name, profile, color):
        if any(item["profile"] == profile for item in self._queue):
            return
        self._queue.append({"name": name, "profile": profile, "color": color})
        self._last = self._queue[0]
        self._sync_repeat()
        play_chime()
        self.changed.emit()

    @Slot()
    def test(self):
        self.push("Test account", TEST_PROFILE, PALETTE[0])

    @Slot(str)
    def on_timer_changed(self, profile):
        if profile == TEST_PROFILE or self._model.isReadyProfile(profile):
            return
        before = len(self._queue)
        self._queue = [item for item in self._queue if item["profile"] != profile]
        if len(self._queue) != before:
            self._sync_repeat()
            self.changed.emit()

    # ---- buttons on the card ----

    @Slot()
    def openCurrent(self):
        current = self._pop()
        if current and current["profile"] != TEST_PROFILE:
            self._model.openProfile(current["profile"])

    @Slot()
    def snoozeCurrent(self):
        current = self._pop()
        if current and current["profile"] != TEST_PROFILE:
            self._model.snoozeProfile(current["profile"])

    @Slot()
    def dismissCurrent(self):
        self._pop()

    # ---- internals ----

    def _pop(self):
        if not self._queue:
            return None
        current = self._queue.pop(0)
        self._last = current
        self._sync_repeat()
        self.changed.emit()
        return current

    def _sync_repeat(self):
        if self._queue and REPEAT_SECONDS > 0:
            if not self._repeat.isActive():
                self._repeat.start()
        else:
            self._repeat.stop()