import json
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
