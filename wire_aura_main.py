import re
from pathlib import Path

MAIN_FILE = Path(__file__).resolve().parent / "main.py"

HOOK_BLOCK = """
# --- AURA STRICT MEMORY & ADAPTIVE LEARNING HOOK ---
try:
    from core.aura_memory import (
        process_explicit_memory_command as _aura_process_memory,
        record_training_example as _aura_record_training,
        resolve_adaptive_alias as _aura_resolve_alias,
    )
except Exception:
    _aura_process_memory = None
    _aura_record_training = None
    _aura_resolve_alias = None


def aura_intercept_input(user_text: str):
    \"\"\"
    Returns a response string if:
    1) User gave an explicit memory command ('store', 'register', 'delete', 'erase memory', Tamil equivalents)
    2) User gave an explicit training command ('train: <input> => <action/response>')
    3) User's command matches a trained alias
    Otherwise returns None so normal AURA pipeline runs untouched (and never auto-stores chat).
    \"\"\"
    text = (user_text or "").strip()
    if not text:
        return None

    # Explicit training command: e.g. "train: open yt => open youtube" or "train: hello => Hi Kailash"
    m_train = re.match(r"^train:\\s*(.+?)\\s*=>\\s*(.+)$", text, flags=re.IGNORECASE)
    if m_train and _aura_record_training:
        src_cmd = m_train.group(1).strip()
        dst_val = m_train.group(2).strip()
        # If dst_val looks like a command/action, map as alias; else record sample response
        if dst_val.lower().startswith(("open ", "launch ", "play ", "close ", "search ", "run ")):
            _aura_record_training(src_cmd, expected_response="", mapped_action=dst_val)
        else:
            _aura_record_training(src_cmd, expected_response=dst_val, mapped_action="")
        return f"AURA trained on: {src_cmd}"

    # Strict memory operations ONLY when explicitly requested
    if _aura_process_memory:
        mem_reply = _aura_process_memory(text)
        if mem_reply is not None:
            return mem_reply

    # Check adaptive learned alias
    if _aura_resolve_alias:
        aliased = _aura_resolve_alias(text)
        if aliased and aliased.lower() != text.lower():
            return f"[AURA Adaptive] Mapped '{text}' -> '{aliased}'"

    return None
# --- END AURA HOOK ---
""".lstrip()


def main() -> None:
    if not MAIN_FILE.exists():
        print(f"main.py not found at {MAIN_FILE}")
        return

    src = MAIN_FILE.read_text(encoding="utf-8")
    if "aura_intercept_input" in src:
        print("aura_intercept_input is already present in main.py.")
        return

    lines = src.splitlines(keepends=True)
    insert_idx = 0
    for i, line in enumerate(lines):
        s = line.strip()
        if s.startswith(("import ", "from ", "#", '"""', "'''")) or s == "":
            insert_idx = i + 1
        else:
            break

    updated = "".join(lines[:insert_idx]) + "\n" + HOOK_BLOCK + "\n" + "".join(lines[insert_idx:])
    MAIN_FILE.write_text(updated, encoding="utf-8")
    print(f"Successfully added aura_intercept_input hook to {MAIN_FILE}.")


if __name__ == "__main__":
    main()