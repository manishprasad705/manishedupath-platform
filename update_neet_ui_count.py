import sqlite3
from pathlib import Path

NEET_JS = Path(r"static\js\neet.js")
DB_PATH = Path("manishedupath.db")


def update_js():
    txt = NEET_JS.read_text(encoding="utf-8", errors="replace")
    lines = txt.splitlines(keepends=True)
    new_lines = []
    for ln in lines:
        if 'value="10"' in ln and "<option" in ln:
            indent = ln[: len(ln) - len(ln.lstrip())]
            new_lines.append(
                f'{indent}<option value="60" selected>60 per subject (180 Total)</option>\n'
                f'{indent}<option value="100">100 per subject (300 Total)</option>\n'
                f'{indent}<option value="500">500 per subject (1500 Total)</option>\n'
                f'{indent}<option value="10">10 per subject (30 Total)</option>\n'
            )
            continue
        ln = ln.replace('|| "10"', '|| "60"')
        new_lines.append(ln)
    NEET_JS.write_text("".join(new_lines), encoding="utf-8")


def reset_active_attempt():
    if not DB_PATH.exists():
        return
    conn = sqlite3.connect(DB_PATH)
    tables = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    if "neet_attempts" in tables:
        conn.execute("UPDATE neet_attempts SET status = 'completed' WHERE status = 'in_progress'")
        conn.commit()
    conn.close()


if __name__ == "__main__":
    update_js()
    reset_active_attempt()
    print("UPDATED static\\js\\neet.js (default 60/subject = 180 total) & reset active attempt.")