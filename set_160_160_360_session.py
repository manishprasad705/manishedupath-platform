import sqlite3
from pathlib import Path

NEET_MOD = Path(r"modules\neet_module.py")
NEET_JS = Path(r"static\js\neet.js")
DB_PATH = Path("manishedupath.db")

COUNTS = {"Physics": 160, "Chemistry": 160, "Biology": 360}


def patch_neet_module():
    txt = NEET_MOD.read_text(encoding="utf-8", errors="replace")

    old_block = '''        for subject in ("Physics", "Chemistry", "Biology"):
            rows = db.execute("SELECT id FROM neet_questions WHERE subject = ?", (subject,)).fetchall()
            ids = [r["id"] for r in rows]
            random.shuffle(ids)
            selected_ids.extend(ids[:per_subject])'''

    new_block = '''        session_counts = {"Physics": 160, "Chemistry": 160, "Biology": 360}
        used_ids = set()
        if "user_id" in locals():
            prev_rows = db.execute(
                "SELECT question_ids_json FROM neet_attempts WHERE user_id = ? ORDER BY id DESC LIMIT 5",
                (user_id,),
            ).fetchall()
            for pr in prev_rows:
                try:
                    import json as _json
                    for qid in _json.loads(pr["question_ids_json"] or "[]"):
                        used_ids.add(qid)
                except Exception:
                    pass

        for subject in ("Physics", "Chemistry", "Biology"):
            target_n = session_counts[subject] if per_subject == 60 else per_subject
            rows = db.execute("SELECT id FROM neet_questions WHERE subject = ?", (subject,)).fetchall()
            all_ids = [r["id"] for r in rows]
            fresh_ids = [qid for qid in all_ids if qid not in used_ids]
            repeat_ids = [qid for qid in all_ids if qid in used_ids]
            random.shuffle(fresh_ids)
            random.shuffle(repeat_ids)
            ordered = fresh_ids + repeat_ids
            selected_ids.extend(ordered[:target_n])'''

    if old_block in txt:
        txt = txt.replace(old_block, new_block, 1)

    txt = txt.replace("per_subject = max(3, min(per_subject, 500))", "per_subject = max(3, min(per_subject, 1000))")
    NEET_MOD.write_text(txt, encoding="utf-8")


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

    updated = "".join(out)
    # Show dynamic total count in header instead of hardcoded /180 if present
    updated = updated.replace("Answered 0/180", "Answered 0/${this.questions.length}")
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
    print("SET SESSION: Physics=160, Chemistry=160, Biology=360 (680/session) with fresh question rotation.")