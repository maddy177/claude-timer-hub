# Claude Timer Hub

A small always-on-top glass widget for Windows that tracks when your Claude usage
limits reset, across several accounts, and reminds you when each one is ready.

I built it because I use several Claude accounts for different projects and kept
forgetting when each one came back.

## What it does

- One row per account, each opening its own Chrome profile (and optionally a specific chat)
- Press **Limit hit** when you run out, and a countdown ring starts (5 hours by default)
- **Edit** a timer with `2h 30m`, `90m`, `3:30pm`, or `clear`
- A glass alert card slides in when an account is ready, with **Open**, **Snooze** and a repeating chime
- Lives in the system tray, can start with Windows, only one copy can run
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

## Build and install

```
python tools/make_icon.py
python tools/build.py
powershell -ExecutionPolicy Bypass -File tools/install.ps1
```

This builds `dist/ClaudeTimerHub/ClaudeTimerHub.exe`, installs it under
`%LOCALAPPDATA%\Programs\ClaudeTimerHub` and adds a Start menu entry.
If the build complains about missing QML modules, run `python tools/build.py --extra-qml`.

## Your data

Everything is stored locally in `%APPDATA%\ClaudeTimerHub`:

| File | Contents |
|---|---|
| `config.json` | Your accounts and settings (see `config.example.json`) |
| `state.json` | Running timers |
| `ui.json` | Widget position and collapsed state |
| `widget.log` | Log of the packaged app, for troubleshooting |

Nothing is sent anywhere. The only network activity is Chrome opening claude.ai.

## Good to know

- The glass effect works by capturing the screen behind the widget, so the widget
  is **hidden from screenshots and screen sharing** by design.
  To take a screenshot, start it with `GLASS_OFF=1` (plain dark panel instead of live blur).
- Exclusive-fullscreen games can cover the widget and the alert card.
- Windows only for now.

## Future Scope

- Future plans do include an experiment model on the latest android versions.
- Scalability to macOS and iOS is dicey.