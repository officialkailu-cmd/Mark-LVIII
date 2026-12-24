import json
import os
import re
import shutil
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
BRIDGE_STATIC = Path(r"C:\Users\sivad\Desktop\jarvis-bridge\static")
STATIC_DIR = BASE_DIR / "static"
MEMORY_DIR = BASE_DIR / "memory"
CORE_DIR = BASE_DIR / "core"

STORED_MEMORY_FILE = MEMORY_DIR / "aura_stored_memory.json"
ADAPTIVE_FILE = MEMORY_DIR / "aura_adaptive_learning.json"
AURA_MEM_MODULE = CORE_DIR / "aura_memory.py"

AURA_MEMORY_CODE = '''import json
import re
from pathlib import Path
from typing import Optional

BASE_DIR = Path(__file__).resolve().parent.parent
MEMORY_DIR = BASE_DIR / "memory"
STORED_MEMORY_FILE = MEMORY_DIR / "aura_stored_memory.json"
ADAPTIVE_FILE = MEMORY_DIR / "aura_adaptive_learning.json"


def _ensure_files() -> None:
    MEMORY_DIR.mkdir(parents=True, exist_ok=True)
    if not STORED_MEMORY_FILE.exists():
        STORED_MEMORY_FILE.write_text(json.dumps({"entries": []}, indent=2, ensure_ascii=False), encoding="utf-8")
    if not ADAPTIVE_FILE.exists():
        ADAPTIVE_FILE.write_text(
            json.dumps({"aliases": {}, "training_samples": []}, indent=2, ensure_ascii=False),
            encoding="utf-8",
        )


def _read_json(path: Path, default: dict) -> dict:
    _ensure_files()
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        if isinstance(data, dict):
            return data
    except Exception:
        pass
    return json.loads(json.dumps(default))


def _write_json(path: Path, payload: dict) -> None:
    _ensure_files()
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")


def process_explicit_memory_command(text: str) -> Optional[str]:
    """
    Strictly handles ONLY explicit commands:
    - 'store ...' / 'register ...' / 'ஸ்டோர் பண்ணு ...' / 'ரெஜிஸ்டர் பண்ணு ...'
    - 'delete ...' / 'remove ...' / 'forget ...' / 'டெலீட் பண்ணு ...'
    - 'erase memory' / 'clear memory' / 'wipe memory' / 'மெமரிய எரேஸ் பண்ணு'
    Normal sentences return None and are NEVER auto-stored in memory.
    """
    raw = (text or "").strip()
    if not raw:
        return None
    low = raw.lower()

    # 1. Erase entire memory
    if any(
        phrase in low
        for phrase in (
            "erase memory",
            "clear memory",
            "wipe memory",
            "delete all memory",
        )
    ) or any(
        phrase in raw
        for phrase in (
            "மெமரிய எரேஸ் பண்ணு",
            "மெமரி எரேஸ் பண்ணு",
            "எல்லா மெமரியையும் அழி",
            "மெமரியை அழி",
        )
    ):
        _write_json(STORED_MEMORY_FILE, {"entries": []})
        _write_json(ADAPTIVE_FILE, {"aliases": {}, "training_samples": []})
        return "AURA memory and adaptive training data have been erased."

    # 2. Delete specific item from memory
    del_match = re.match(
        r"^(?:delete|remove|forget)\s+(.+?)(?:\s+from\s+memory)?$",
        raw,
        flags=re.IGNORECASE,
    )
    if del_match or "டெலீட் பண்ணு" in raw:
        if del_match:
            target = del_match.group(1).strip()
        else:
            target = re.sub(r"டெலீட் பண்ணு|மெமரில இருந்து|மெமரியில் இருந்து", "", raw).strip()
        data = _read_json(STORED_MEMORY_FILE, {"entries": []})
        entries = data.get("entries", [])
        before = len(entries)
        t_low = target.lower()
        kept = [e for e in entries if t_low not in str(e.get("value", "")).lower()]
        data["entries"] = kept
        _write_json(STORED_MEMORY_FILE, data)
        removed = before - len(kept)
        if removed > 0:
            return f"Deleted {removed} matching item(s) from AURA memory."
        return "No matching item found in AURA memory to delete."

    # 3. Store / Register ONLY when explicitly requested
    store_match = re.match(r"^(?:store|register)\s+(.+)$", raw, flags=re.IGNORECASE)
    if store_match or "ஸ்டோர் பண்ணு" in raw or "ரெஜிஸ்டர் பண்ணு" in raw:
        if store_match:
            payload = store_match.group(1).strip()
        else:
            payload = re.sub(r"ஸ்டோர் பண்ணு|ரெஜிஸ்டர் பண்ணு", "", raw).strip()
        if not payload:
            return "Please specify what to store in AURA memory."
        data = _read_json(STORED_MEMORY_FILE, {"entries": []})
        entries = data.get("entries", [])
        entries.append({"value": payload})
        data["entries"] = entries
        _write_json(STORED_MEMORY_FILE, data)
        return f"Stored in AURA memory: {payload}"

    return None


def record_training_example(user_input: str, expected_response: str = "", mapped_action: str = "") -> str:
    """
    Self / adaptive learning trainer: records explicit training examples or aliases
    so AURA adapts to repeated patterns and user preferences.
    """
    clean_in = (user_input or "").strip()
    if not clean_in:
        return "Empty training input."
    data = _read_json(ADAPTIVE_FILE, {"aliases": {}, "training_samples": []})
    if mapped_action.strip():
        data["aliases"][clean_in.lower()] = mapped_action.strip()
    data["training_samples"].append(
        {
            "input": clean_in,
            "response": (expected_response or "").strip(),
            "action": (mapped_action or "").strip(),
        }
    )
    _write_json(ADAPTIVE_FILE, data)
    return "AURA adapted to new training data."


def resolve_adaptive_alias(command: str) -> Optional[str]:
    clean = (command or "").strip().lower()
    if not clean:
        return None
    data = _read_json(ADAPTIVE_FILE, {"aliases": {}, "training_samples": []})
    return data.get("aliases", {}).get(clean)
'''


def copy_aura_assets() -> None:
    STATIC_DIR.mkdir(parents=True, exist_ok=True)
    MEMORY_DIR.mkdir(parents=True, exist_ok=True)
    for candidate in ("aura_gif.gif", "aura_gif", "aura.png", "aura"):
        src = BRIDGE_STATIC / candidate
        if src.exists() and src.is_file():
            dst_name = "aura_gif.gif" if "gif" in candidate else "aura.png"
            shutil.copy2(src, STATIC_DIR / dst_name)


def update_files_to_aura_red() -> list[str]:
    skip_dirs = {".git", "__pycache__", ".venv", "venv", "env", "node_modules", "models"}
    updated = []

    blue_to_red_hex = {
        "#00d4ff": "#ef4444",
        "#00b4d8": "#dc2626",
        "#38bdf8": "#f87171",
        "#6366f1": "#ef4444",
        "#070b14": "#120507",
        "#0d1526": "#1f080c",
        "#121d33": "#2b0b11",
    }

    for root, dirs, files in os.walk(BASE_DIR):
        dirs[:] = [d for d in dirs if d not in skip_dirs]
        for fname in files:
            fpath = Path(root) / fname
            if fpath.name == "setup_aura_complete.py":
                continue
            if fpath.suffix.lower() not in {".py", ".html", ".css", ".js", ".json", ".txt", ".md"}:
                continue
            try:
                original = fpath.read_text(encoding="utf-8")
            except Exception:
                continue

            text = original
            for old_hex, new_hex in blue_to_red_hex.items():
                text = re.sub(re.escape(old_hex), new_hex, text, flags=re.IGNORECASE)

            text = re.sub(r"\bJARVIS\b", "AURA", text)
            text = re.sub(r"\bJarvis\b", "Aura", text)
            text = re.sub(r"\bMark-LVIII\b", "AURA", text)
            text = re.sub(r"\bMARK LVIII\b", "AURA", text)

            if text != original:
                fpath.write_text(text, encoding="utf-8")
                updated.append(str(fpath.relative_to(BASE_DIR)))

    return updated


def main() -> None:
    copy_aura_assets()
    AURA_MEM_MODULE.write_text(AURA_MEMORY_CODE, encoding="utf-8")
    if not STORED_MEMORY_FILE.exists():
        STORED_MEMORY_FILE.write_text(json.dumps({"entries": []}, indent=2, ensure_ascii=False), encoding="utf-8")
    if not ADAPTIVE_FILE.exists():
        ADAPTIVE_FILE.write_text(
            json.dumps({"aliases": {}, "training_samples": []}, indent=2, ensure_ascii=False),
            encoding="utf-8",
        )
    changed = update_files_to_aura_red()
    print("AURA setup finished.")
    print(f"Created module: {AURA_MEM_MODULE}")
    print(f"Updated {len(changed)} file(s) to AURA & Red theme.")
    for item in changed[:25]:
        print(" -", item)


if __name__ == "__main__":
    main()