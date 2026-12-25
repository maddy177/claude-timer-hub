# Claude Timer Hub

A small glass widget for Windows that tracks when your Claude usage limits reset,
across several accounts, and reminds you when each one is ready.

I built it because I use several Claude accounts for different projects and kept
forgetting when each one came back.

## What it does

- One row per account, each opening its own Chrome profile (and optionally a specific chat)
- Press **Limit hit** when you run out, and a countdown starts (5 hours by default)
- **Edit** a timer with `2h 30m`, `90m`, `3:30pm`, or `clear`
- Each account has a progress ring: it fills as the wait runs down and is full when the
  account is ready. Rings use one fixed window (the `limit_hours` setting), so equal time
  left always looks equal
- A glass alert card slides in when an account is ready, with **Open**, **Snooze** and a repeating chime
- Two placement modes, switched with the pin button in the header (or the tray menu):
  **always on top** (default) or **stick to desktop**, where the widget sits on the
  desktop below all other windows
- Has a normal taskbar button you can pin. The ✕ button closes the window but keeps the
  app running in the tray so alerts still fire; bring it back from the tray icon or the
  taskbar icon
- Tray menu: hide or show, stick to desktop, test alert, start with Windows, quit
- Can start with Windows (minimized), and only one copy can run
- Live frosted-glass blur of whatever is behind the widget

It does **not** automate Claude in any way. It only opens links and counts time; you do the clicking.

## Requirements

- Windows 10 (version 2004 or newer) or Windows 11
- Google Chrome with a separate profile for each account
- Python 3.10+ to run from source

## Run from source

```
python -m pip install -r requirements.txt
python widget/main.py
```

Press **Ctrl+Q** to quit, or use the tray icon menu.
Don't pin the source copy to the taskbar; pin the installed app instead (see below).

## Build and install

```
python tools/make_icon.py
python tools/build.py
powershell -ExecutionPolicy Bypass -File tools/install.ps1
```

This builds `dist/ClaudeTimerHub/ClaudeTimerHub.exe`, installs it under
`%LOCALAPPDATA%\Programs\ClaudeTimerHub` and adds a Start menu entry.
If the build complains about missing QML modules, run `python tools/build.py --extra-qml`.

Run the installed copy day to day and pin it to the taskbar from its running button.
To upgrade, rebuild and run the install script again. Your data is kept.

## Your data

Everything is stored locally in `%APPDATA%\ClaudeTimerHub`:

| File | Contents |
|---|---|
| `config.json` | Your accounts and settings (see `config.example.json`) |
| `state.json` | Running timers |
| `ui.json` | Widget position and placement mode |
| `widget.log` | Log of the packaged app, for troubleshooting |

Nothing is sent anywhere. The only network activity is Chrome opening claude.ai.

## Good to know

- The glass effect works by capturing the screen behind the widget, so the widget
  is **hidden from screenshots and screen sharing** by design (its taskbar preview
  may look blank too).
  To take a screenshot, start it with `GLASS_OFF=1` (plain dark panel instead of live blur).
- In **stick to desktop** mode the widget can't be minimized, it comes forward while you
  use it, and it drops back when you click elsewhere.
- Exclusive-fullscreen games can cover the widget and the alert card.
- Only one copy can run at a time. If a packaged copy is already running, starting the
  source copy just brings the packaged one forward.
- Windows only for now.

## Future Scope

- Future plans do include an experiment model on the latest android versions.
- Scalability to macOS and iOS is dicey.