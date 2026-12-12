import sqlite3
from pathlib import Path

NEET_MOD = Path(r"modules\neet_module.py")
NEET_JS = Path(r"static\js\neet.js")
DB_PATH = Path("manishedupath.db")


def patch_neet_module():
    lines = NEET_MOD.read_text(encoding="utf-8", errors="replace").splitlines(keepends=True)
    out = []
    replaced = False

    for ln in lines:
        if "selected_ids.extend(ids[:per_subject])" in ln and not replaced:
            indent = ln[: len(ln) - len(ln.lstrip())]
            out.append(
                f"{indent}_session_map = {{'Physics': 160, 'Chemistry': 160, 'Biology': 360}}\n"
                f"{indent}_target_n = _session_map.get(subject, per_subject) if per_subject == 60 else per_subject\n"
                f"{indent}_used = set()\n"
                f"{indent}if 'user_id' in locals():\n"
                f"{indent}    import json as _j\n"
                f"{indent}    for _pr in db.execute('SELECT question_ids_json FROM neet_attempts WHERE user_id = ? ORDER BY id DESC LIMIT 5', (user_id,)).fetchall():\n"
                f"{indent}        try:\n"
                f"{indent}            _used.update(_j.loads(_pr['question_ids_json'] or '[]'))\n"
                f"{indent}        except Exception:\n"
                f"{indent}            pass\n"
                f"{indent}_fresh = [qid for qid in ids if qid not in _used]\n"
                f"{indent}_seen = [qid for qid in ids if qid in _used]\n"
                f"{indent}random.shuffle(_fresh)\n"
                f"{indent}random.shuffle(_seen)\n"
                f"{indent}_pool = _fresh + _seen\n"
                f"{indent}selected_ids.extend(_pool[:_target_n])\n"
            )
            replaced = True
            continue
        out.append(ln)

    txt = "".join(out)
    txt = txt.replace("per_subject = max(3, min(per_subject, 500))", "per_subject = max(3, min(per_subject, 1000))")
    NEET_MOD.write_text(txt, encoding="utf-8")
    return replaced


def patch_neet_js():
    txt = NEET_JS.read_text(encoding="utf-8", errors="replace")
    lines = txt.splitlines(keepends=True)
    out = []
    replaced_opts = False
    for ln in lines:
        if "<option" in ln and 'value="60"' in ln and not replaced_opts:
            indent = ln[: len(ln) - len(ln.lstrip())]
            out.append(
                f'{indent}<option value="60" selected>Session Mix: P160 + C160 + B360 (680 Total)</option>\n'
                f'{indent}<option value="160">160 per subject (480 Total)</option>\n'
                f'{indent}<option value="360">360 per subject (1080 Total)</option>\n'
            )
            replaced_opts = True
            continue
        out.append(ln)

    updated = "".join(out).replace("Answered 0/180", "Answered 0/${this.questions.length}")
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
    ok = patch_neet_module()
    patch_neet_js()
    reset_active_attempt()
    print(f"PATCHED_MODULE={ok} | SESSION=P160+C160+B360 (680/session) | FRESH_ROTATION=ON")