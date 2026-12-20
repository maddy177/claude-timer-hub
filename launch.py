import subprocess

CHROME_PATH = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
PROFILE_DIR = "Profile 1"
URL = "https://claude.ai"

subprocess.Popen([CHROME_PATH, f"--profile-directory={PROFILE_DIR}", URL])