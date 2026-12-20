import json
import tkinter as tk
from datetime import datetime, timedelta
from tkinter import messagebox

from launch import load_config, launch_account
from state import load_state, save_state


def open_account(chrome_path, account):
    try:
        launch_account(chrome_path, account)
    except FileNotFoundError:
        messagebox.showerror(
            "Chrome not found",
            f"Couldn't find Chrome at:\n{chrome_path}\n\nFix 'chrome_path' in config.json.",
        )


def mark_limit_hit(state, profile, hours):
    now = datetime.now()
    state[profile] = {
        "hit_at": now.isoformat(),
        "ready_at": (now + timedelta(hours=hours)).isoformat(),
    }
    save_state(state)


def format_status(entry):
    if entry is None:
        return "Ready ✅"

    ready_at = datetime.fromisoformat(entry["ready_at"])
    remaining = ready_at - datetime.now()
    total_seconds = int(remaining.total_seconds())

    if total_seconds <= 0:
        return "Ready ✅"

    hours, rest = divmod(total_seconds, 3600)
    minutes, seconds = divmod(rest, 60)
    return f"Ready in {hours}h {minutes:02d}m {seconds:02d}s"


def main():
    root = tk.Tk()
    root.title("Claude Timer Hub")
    root.geometry("460x340")
    root.resizable(False, False)

    try:
        config = load_config()
    except FileNotFoundError:
        messagebox.showerror(
            "Config missing",
            "config.json not found.\nCopy config.example.json to config.json and edit it.",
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

    def update_labels():
        for account in accounts:
            profile = account["profile"]
            text = format_status(state.get(profile))
            status_labels[profile].config(text=text)

    def tick():
        update_labels()
        root.after(1000, tick)

    def on_limit_hit(profile):
        mark_limit_hit(state, profile, limit_hours)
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

        status_label = tk.Label(row, text="", font=("Segoe UI", 10), width=20)
        status_label.pack(side="left", padx=8)
        status_labels[profile] = status_label

        limit_button = tk.Button(
            row,
            text="Limit hit",
            command=lambda p=profile: on_limit_hit(p),
        )
        limit_button.pack(side="right")

    tick()
    root.mainloop()


if __name__ == "__main__":
    main()