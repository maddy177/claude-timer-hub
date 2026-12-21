import json
import queue
import socket
import sys
import tkinter as tk
import winsound
from datetime import datetime, timedelta
from tkinter import messagebox, simpledialog

from launch import load_config, launch_account
from state import load_state, save_state
from timeparse import parse_ready_time
from tray import start_tray

LOCK_PORT = 47653
EDIT_PROMPT = (
    "When will it be ready?\n\n"
    "  2h 30m    (from now)\n"
    "  90m       (from now)\n"
    "  3:30pm    (clock time)\n"
    "  15:30     (24-hour clock)\n"
    "  clear     (mark as ready)"
)


def acquire_lock():
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        sock.bind(("127.0.0.1", LOCK_PORT))
    except OSError:
        return None
    return sock


def open_account(chrome_path, account):
    try:
        launch_account(chrome_path, account)
    except FileNotFoundError:
        messagebox.showerror(
            "Chrome not found",
            f"Couldn't find Chrome at:\n{chrome_path}\n\nFix 'chrome_path' in config.json.",
        )


def set_timer(state, profile, hit_at, ready_at):
    state[profile] = {
        "hit_at": hit_at.isoformat(),
        "ready_at": ready_at.isoformat(),
        "notified": False,
    }
    save_state(state)


def format_status(entry):
    if entry is None:
        return "Ready ✅"

    ready_at = datetime.fromisoformat(entry["ready_at"])
    total_seconds = int((ready_at - datetime.now()).total_seconds())

    if total_seconds <= 0:
        return "Ready ✅"

    hours, rest = divmod(total_seconds, 3600)
    minutes, seconds = divmod(rest, 60)
    return f"Ready in {hours}h {minutes:02d}m {seconds:02d}s\n(at {ready_at:%I:%M %p})"


def notify(root, name):
    winsound.MessageBeep()
    root.deiconify()
    root.lift()
    root.attributes("-topmost", True)
    messagebox.showinfo("Claude is ready", f"{name} is ready to continue!", parent=root)
    root.attributes("-topmost", False)


def main():
    lock = acquire_lock()
    if lock is None:
        hidden = tk.Tk()
        hidden.withdraw()
        messagebox.showinfo(
            "Already running",
            "Claude Timer Hub is already running.\nLook for its icon near the clock "
            "(you may need to click the ^ arrow).",
        )
        hidden.destroy()
        return

    root = tk.Tk()
    root.title("Claude Timer Hub")
    root.geometry("560x340")
    root.resizable(False, False)

    try:
        config = load_config()
    except FileNotFoundError:
        messagebox.showerror(
            "Config missing",
            "config.json not found next to the app.\n"
            "Copy config.example.json to config.json and edit it.",
        )
        root.destroy()
        return
    except json.JSONDecodeError:
        messagebox.showerror(
            "Config error",
            "config.json has a typo (check commas and quotes).",
        )
        root.destroy()
        return

    chrome_path = config["chrome_path"]
    limit_hours = config.get("limit_hours", 5)
    accounts = config["accounts"]
    state = load_state()
    status_labels = {}
    commands = queue.Queue()
    tray_icon = start_tray(commands)

    def show_window():
        root.deiconify()
        root.lift()
        root.focus_force()

    def quit_app():
        tray_icon.stop()
        root.destroy()

    def process_commands():
        while True:
            try:
                command = commands.get_nowait()
            except queue.Empty:
                break
            if command == "show":
                show_window()
            elif command == "quit":
                quit_app()
                break

    def update_labels():
        for account in accounts:
            profile = account["profile"]
            text = format_status(state.get(profile))
            status_labels[profile].config(text=text)

    def check_ready():
        for account in accounts:
            profile = account["profile"]
            entry = state.get(profile)
            if entry is None or entry.get("notified"):
                continue
            if datetime.fromisoformat(entry["ready_at"]) <= datetime.now():
                entry["notified"] = True
                save_state(state)
                notify(root, account["name"])

    def tick():
        update_labels()
        root.after(1000, tick)
        check_ready()
        process_commands()

    def on_limit_hit(profile):
        now = datetime.now()
        set_timer(state, profile, now, now + timedelta(hours=limit_hours))
        update_labels()

    def on_edit(profile):
        text = simpledialog.askstring("Edit timer", EDIT_PROMPT, parent=root)
        if text is None:
            return

        if text.strip().lower() in ("clear", "ready"):
            state.pop(profile, None)
            save_state(state)
            update_labels()
            return

        ready_at = parse_ready_time(text)
        if ready_at is None:
            messagebox.showerror(
                "Couldn't understand that",
                f"'{text}' isn't a format I know.\n\n{EDIT_PROMPT}",
                parent=root,
            )
            return

        previous = state.get(profile)
        if previous:
            hit_at = datetime.fromisoformat(previous["hit_at"])
        else:
            hit_at = datetime.now()
        set_timer(state, profile, hit_at, ready_at)
        update_labels()

    for account in accounts:
        profile = account["profile"]

        row = tk.Frame(root)
        row.pack(fill="x", padx=15, pady=6)

        open_button = tk.Button(
            row,
            text=account["name"],
            font=("Segoe UI", 11),
            width=14,
            height=2,
            command=lambda acc=account: open_account(chrome_path, acc),
        )
        open_button.pack(side="left")

        status_label = tk.Label(row, text="", font=("Segoe UI", 10), width=22)
        status_label.pack(side="left", padx=8)
        status_labels[profile] = status_label

        limit_button = tk.Button(
            row,
            text="Limit hit",
            command=lambda p=profile: on_limit_hit(p),
        )
        limit_button.pack(side="right")

        edit_button = tk.Button(
            row,
            text="Edit",
            command=lambda p=profile: on_edit(p),
        )
        edit_button.pack(side="right", padx=4)

    root.protocol("WM_DELETE_WINDOW", root.withdraw)
    if "--minimized" in sys.argv:
        root.withdraw()

    tick()
    root.mainloop()


if __name__ == "__main__":
    main()