# system_actions.py
import os
import subprocess
from pathlib import Path

ALLOWED_APPS = {
    "notepad": "notepad.exe",
    "calculator": "calc.exe",
    "chrome": r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    "downloads": str(Path.home() / "Downloads"),
    "documents": str(Path.home() / "Documents"),
}


def open_target(name: str) -> str:
    key = name.strip().lower()
    target = ALLOWED_APPS.get(key)
    if not target:
        return f"'{name}' is not in ALLOWED_APPS."

    if os.path.isdir(target):
        os.startfile(target)
        return f"Opened folder: {target}"

    subprocess.Popen([target])
    return f"Opened app: {name}"