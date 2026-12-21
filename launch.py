import json
import subprocess
from paths import APP_DIR

def load_config():
    with open(APP_DIR / "config.json", "r", encoding="utf-8") as f:
        return json.load(f)


def launch_account(chrome_path, account):
    subprocess.Popen([
        chrome_path,
        f"--profile-directory={account['profile']}",
        account["url"],
    ])


def main():
    config = load_config()
    accounts = config["accounts"]

    print("Which account do you want to open?")
    for number, account in enumerate(accounts, start=1):
        print(f"{number}. {account['name']}")

    choice = int(input("Enter a number: "))
    launch_account(config["chrome_path"], accounts[choice - 1])


if __name__ == "__main__":
    main()