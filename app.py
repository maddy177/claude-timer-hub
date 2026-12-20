import json
import subprocess
import tkinter as tk
from tkinter import messagebox

from launch import load_config, launch_account


def open_account(chrome_path, account):
    try:
        launch_account(chrome_path, account)
    except FileNotFoundError:
        messagebox.showerror(
            "Chrome not found",
            f"Couldn't find Chrome at:\n{chrome_path}\n\nFix 'chrome_path' in config.json.",
        )


def main():
    root = tk.Tk()
    root.title("Claude Timer Hub")
    root.geometry("320x320")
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

    for account in config["accounts"]:
        button = tk.Button(
            root,
            text=account["name"],
            font=("Segoe UI", 12),
            height=2,
            command=lambda acc=account: open_account(chrome_path, acc),
        )
        button.pack(fill="x", padx=20, pady=6)

    root.mainloop()


if __name__ == "__main__":
    main()