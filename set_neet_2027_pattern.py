import sqlite3
from pathlib import Path

NEET_MOD = Path(r"modules\neet_module.py")
NEET_JS = Path(r"static\js\neet.js")
DB_PATH = Path("manishedupath.db")


def patch_neet_module():
    txt = NEET_MOD.read_text(encoding="utf-8", errors="replace")
    txt = txt.replace(
        "_session_map = {'Physics': 160, 'Chemistry': 160, 'Biology': 360}",
        "_session_map = {'Physics': 45, 'Chemistry': 45, 'Biology': 90}",
    )
    txt = txt.replace(
        "_target_n = _session_map.get(subject, per_subject) if per_subject == 60 else per_subject",
        "_target_n = _session_map.get(subject, per_subject) if per_subject in (60, 180, 45) else per_subject",
    )
    NEET_MOD.write_text(txt, encoding="utf-8")


def patch_neet_js():
    txt = NEET_JS.read_text(encoding="utf-8", errors="replace")
    lines = txt.splitlines(keepends=True)
    out = []
    replaced_opts = False
    for ln in lines:
        if "<option" in ln and ('value="60"' in ln or 'value="160"' in ln or 'value="360"' in ln or 'value="10"' in ln) and not replaced_opts:
            indent = ln[: len(ln) - len(ln.lstrip())]
            out.append(
                f'{indent}<option value="60" selected>NEET 2027 Standard: P45 + C45 + B90 (180 Qs / 720 Marks)</option>\n'
                f'{indent}<option value="160">Extended Practice: P160 + C160 + B360 (680 Qs)</option>\n'
                f'{indent}<option value="10">Quick Test: P10 + C10 + B10 (30 Qs)</option>\n'
            )
            replaced_opts = True
            continue
        out.append(ln)

    updated = "".join(out)
    updated = updated.replace("Answered 0/680", "Answered 0/${this.questions.length}")
    NEET_JS.write_text(updated, encoding="utf-8")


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
    patch_neet_module()
    patch_neet_js()
    reset_active_attempt()
    print("APPLIED NEET 2027 PATTERN: Physics=45, Chemistry=45, Biology=90 (180 Total / 720 Marks).")