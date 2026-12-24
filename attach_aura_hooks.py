from pathlib import Path

MAIN_FILE = Path(__file__).resolve().parent / "main.py"

MARKER_START = "# === AURA ACTIVE CALLS START ==="
MARKER_END = "# === AURA ACTIVE CALLS END ==="


def main() -> None:
    if not MAIN_FILE.exists():
        print("main.py not found.")
        return

    text = MAIN_FILE.read_text(encoding="utf-8")
    if "aura_intercept_input" not in text:
        print("Warning: aura_intercept_input definition not found in main.py. Run wire_aura_main.py first.")
        return

    if MARKER_START in text:
        print("AURA active calls are already attached in main.py.")
        return

    lines = text.splitlines(keepends=True)
    hooked_count = 0

    # Find lines where dashboard or user command text is extracted/dispatched
    new_lines = []
    for line in lines:
        stripped = line.lstrip()
        indent = line[: len(line) - len(stripped)]

        # Hook right after dashboard command text or remote command handling if present
        if (
            hooked_count == 0
            and ("self.wake(reason=" in line or 'f"[Dashboard] Dropped command' in line)
        ):
            new_lines.append(f"{indent}{MARKER_START}\n")
            new_lines.append(f"{indent}try:\n")
            new_lines.append(f"{indent}    _aura_cmd_src = locals().get('text') or locals().get('cmd') or locals().get('command') or ''\n")
            new_lines.append(f"{indent}    _aura_res = aura_intercept_input(_aura_cmd_src)\n")
            new_lines.append(f"{indent}    if _aura_res:\n")
            new_lines.append(f"{indent}        print(f'[AURA] {{_aura_res}}')\n")
            new_lines.append(f"{indent}except Exception:\n")
            new_lines.append(f"{indent}    pass\n")
            new_lines.append(f"{indent}{MARKER_END}\n")
            hooked_count += 1

        new_lines.append(line)

    # Also append a standalone CLI helper function at the bottom so you can test memory/training anytime
    cli_block = f"""
{MARKER_START}
def aura_cli_test(prompt_text: str) -> str:
    res = aura_intercept_input(prompt_text)
    return res if res is not None else f"[AURA Normal Mode] Handled: {{prompt_text}}"
{MARKER_END}
"""
    new_lines.append(cli_block)

    MAIN_FILE.write_text("".join(new_lines), encoding="utf-8")
    print(f"Attached AURA hook blocks ({hooked_count} inline + aura_cli_test) in {MAIN_FILE}.")


if __name__ == "__main__":
    main()