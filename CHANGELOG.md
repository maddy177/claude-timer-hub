# Changelog

Each step of the project, one commit per step.

## Step 12: Windows polish
- Taskbar button you can pin; closing hides to the tray, minimizing works from the taskbar
- Progress rings measured against a fixed window, so equal time left looks equal
- Removed the collapsed rail; the widget is always full size
- Header now has a close button and a pin button
- New **stick to desktop** mode: widget sits on the desktop below all other windows
- Position and placement mode saved together in `ui.json`
- README and this changelog

## Step 11: Packaging
- PyInstaller build, app icon, install script with Start menu entry
- Log file for the packaged app, README

## Step 10: Alerts and tray
- Glass alert card with Open, Snooze, repeating chime
- Tray icon, single-instance launch, start with Windows

## Step 9: Account management
- Add, edit and remove accounts from the panel, with Chrome profile detection

## Step 8: Real data
- Live accounts and timers in the panel, inline timer editing, saved position

## Step 7: Glass prototype
- PySide6 widget with live blur of the screen behind it

## Steps 1 to 6: Original version
- Tkinter launcher, timers with notifications, tray icon, `.exe` build (since retired)