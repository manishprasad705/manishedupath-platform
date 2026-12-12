import sqlite3
from pathlib import Path

DB_PATH = Path("manishedupath.db")
NEET_MOD = Path(r"modules\neet_module.py")
TARGET_PER_SUBJECT = 10000

TEMPLATES = {
    "Physics": [
        ("Which semiconductor device is primarily used as a voltage regulator?", "LED", "Photodiode", "Zener diode", "Solar cell", "C", "Zener diode operates in reverse breakdown region to maintain a constant voltage."),
        ("What is the SI unit of magnetic flux?", "Tesla", "Weber", "Henry", "Gauss", "B", "Magnetic flux is measured in Webers (Wb)."),
        ("De Broglie wavelength of a particle is inversely proportional to its:", "Energy", "Momentum", "Charge", "Frequency", "B", "By de Broglie relation, lambda = h / p."),
        ("In Young's double-slit experiment, fringe width increases if:", "Wavelength increases", "Slit separation increases", "Screen distance decreases", "Medium refractive index increases", "A", "Fringe width beta = (lambda * D) / d."),
    ],
    "Chemistry": [
        ("Which orbital has a spherical shape?", "p-orbital", "d-orbital", "s-orbital", "f-orbital", "C", "An s-orbital is spherically symmetrical around the nucleus."),
        ("What is the pH of a neutral aqueous solution at 25 degree Celsius?", "0", "1", "7", "14", "C", "Pure water at 25 C has pH = 7."),
        ("Which element has the highest electronegativity on the Pauling scale?", "Oxygen", "Chlorine", "Fluorine", "Nitrogen", "C", "Fluorine has the highest electronegativity on the Pauling scale."),
        ("Which gas is liberated when active metals react with dilute acids?", "Oxygen", "Hydrogen", "Nitrogen", "Chlorine", "B", "Active metals displace hydrogen from dilute acids."),
    ],
    "Biology": [
        ("Which organelle is known as the powerhouse of the cell?", "Ribosome", "Mitochondria", "Golgi apparatus", "Lysosome", "B", "Mitochondria generate ATP via cellular respiration."),
        ("DNA replication in prokaryotes takes place in the:", "Nucleus", "Cytoplasm", "Mitochondria", "Endoplasmic reticulum", "B", "Prokaryotes lack a membrane-bound nucleus."),
        ("Which blood group is known as the universal donor for red blood cells?", "AB+", "O-", "A+", "B-", "B", "O negative RBCs lack A, B, and Rh antigens."),
        ("Photosynthesis in plants primarily occurs in the:", "Chloroplast", "Vacuole", "Peroxisome", "Centrosome", "A", "Chloroplasts contain chlorophyll for photosynthesis."),
    ],
}


def update_neet_module():
    txt = NEET_MOD.read_text(encoding="utf-8")
    txt = txt.replace('("Physics", "Chemistry", "Math")', '("Physics", "Chemistry", "Biology")')
    txt = txt.replace('per_subject = int(data.get("per_subject", 10))', 'per_subject = int(data.get("per_subject", 60))')
    txt = txt.replace("per_subject = max(3, min(per_subject, 30))", "per_subject = max(3, min(per_subject, 500))")
    NEET_MOD.write_text(txt, encoding="utf-8")


def rebuild_neet_questions_without_math_check(conn):
    row = conn.execute(
        "SELECT sql FROM sqlite_master WHERE type='table' AND name='neet_questions'"
    ).fetchone()
    if not row or not row[0]:
        return
    create_sql = row[0]
    if "('Physics', 'Chemistry', 'Math')" not in create_sql:
        return

    new_sql = create_sql.replace(
        "('Physics', 'Chemistry', 'Math')",
        "('Physics', 'Chemistry', 'Biology', 'Math')",
    ).replace(
        "CREATE TABLE neet_questions",
        "CREATE TABLE neet_questions_new",
        1,
    )

    cols = [r[1] for r in conn.execute("PRAGMA table_info(neet_questions)").fetchall()]
    col_list = ", ".join(cols)

    conn.execute("PRAGMA foreign_keys=OFF")
    conn.execute("DROP TABLE IF EXISTS neet_questions_new")
    conn.execute(new_sql)
    conn.execute(f"INSERT INTO neet_questions_new ({col_list}) SELECT {col_list} FROM neet_questions")
    conn.execute("DROP TABLE neet_questions")
    conn.execute("ALTER TABLE neet_questions_new RENAME TO neet_questions")
    conn.execute("UPDATE neet_questions SET subject = 'Biology' WHERE lower(subject) = 'math'")
    conn.execute("PRAGMA foreign_keys=ON")


def seed_30k():
    conn = sqlite3.connect(DB_PATH)
    rebuild_neet_questions_without_math_check(conn)

    cols = [r[1] for r in conn.execute("PRAGMA table_info(neet_questions)").fetchall()]

    tables = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    if "neet_attempts" in tables:
        conn.execute("UPDATE neet_attempts SET status = 'completed' WHERE status = 'in_progress'")

    counts_summary = {}
    for subj, items in TEMPLATES.items():
        cur_cnt = conn.execute(
            "SELECT COUNT(*) FROM neet_questions WHERE lower(subject) = lower(?)",
            (subj,),
        ).fetchone()[0]

        existing_q = {
            r[0] for r in conn.execute(
                "SELECT question_text FROM neet_questions WHERE lower(subject) = lower(?)",
                (subj,),
            ) if r[0]
        }

        idx = 1
        while cur_cnt < TARGET_PER_SUBJECT:
            q_base, a, b, c, d, ans, exp = items[(idx - 1) % len(items)]
            q_text = f"[{subj} Q#{idx:05d}] {q_base}"
            if q_text in existing_q:
                idx += 1
                continue

            row = {
                "subject": subj,
                "topic": f"{subj} Syllabus - Part {((idx - 1) // 50) + 1}",
                "difficulty": ["Easy", "Medium", "Hard"][idx % 3],
                "question_text": q_text,
                "option_a": f"{a} ({idx})",
                "option_b": f"{b} ({idx})",
                "option_c": f"{c} ({idx})",
                "option_d": f"{d} ({idx})",
                "correct_option": ans,
                "explanation": exp,
                "marks": 4,
                "negative_marks": 1,
                "is_active": 1,
            }
            valid = {k: v for k, v in row.items() if k in cols}
            conn.execute(
                f"INSERT INTO neet_questions ({', '.join(valid.keys())}) VALUES ({', '.join('?' for _ in valid)})",
                list(valid.values()),
            )
            existing_q.add(q_text)
            cur_cnt += 1
            idx += 1

        counts_summary[subj] = conn.execute(
            "SELECT COUNT(*) FROM neet_questions WHERE lower(subject) = lower(?)",
            (subj,),
        ).fetchone()[0]

    for folder in [Path("templates"), Path("static")]:
        if folder.exists():
            for f in folder.rglob("*"):
                if f.suffix.lower() in {".html", ".js"}:
                    t = f.read_text(encoding="utf-8", errors="replace")
                    if "Physics, Chemistry & Math" in t:
                        f.write_text(t.replace("Physics, Chemistry & Math", "Physics, Chemistry & Biology"), encoding="utf-8")

    conn.commit()
    total = conn.execute("SELECT COUNT(*) FROM neet_questions").fetchone()[0]
    conn.close()
    print(f"SUBJECT COUNTS: {counts_summary} | TOTAL BANK: {total}")


if __name__ == "__main__":
    update_neet_module()
    seed_30k()