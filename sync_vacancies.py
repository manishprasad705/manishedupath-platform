import json
import sqlite3
from datetime import datetime
from pathlib import Path

DB_CANDIDATES = [
    Path("g.db"),
    Path("database.db"),
    Path("instance/app.db"),
]

SAMPLE_VACANCIES = [
    {
        "title": "Production Planning & Fabrication Engineer",
        "company": "Naukri Partner - Precision Steel & Switchgear",
        "location": "Dammam / India",
        "job_type": "Full-Time",
        "skills_required": "Production Planning, Sheet Metal Fabrication, SAP/ERP, Quality Control",
        "description": "Recent vacancy synced from Naukri board: manage shop-floor schedules, BOM coordination, and fabrication quality.",
    },
    {
        "title": "Mechanical Design & CAD Engineer",
        "company": "Monster/Foundit Partner - Industrial Systems",
        "location": "Ahmedabad / Remote-Hybrid",
        "job_type": "Full-Time",
        "skills_required": "AutoCAD, SolidWorks, Mechanical Drafting, Structural Layout",
        "description": "Recent vacancy synced from Monster board: prepare engineering layouts, fabrication drawings, and revisions.",
    },
    {
        "title": "Python & Web Automation Developer",
        "company": "Naukri Partner - EdTech & Ops",
        "location": "Remote / Patna",
        "job_type": "Contract",
        "skills_required": "Python, Flask, HTML, JavaScript, SQLite",
        "description": "Recent vacancy synced from Naukri board: build internal dashboards, reporting scripts, and workflow tools.",
    },
    {
        "title": "Electrical & Transformer Tank Estimator",
        "company": "Monster/Foundit Partner - Power Equipment",
        "location": "Dammam / Vadodara",
        "job_type": "Full-Time",
        "skills_required": "BOM Costing, Transformer Fabrication, Welding Standards, Excel",
        "description": "Recent vacancy synced from Monster board: estimate material requirements, fabrication hours, and vendor quotes.",
    },
]


def find_db():
    for p in DB_CANDIDATES:
        if p.exists():
            return p
    for p in Path(".").rglob("*.db"):
        try:
            conn = sqlite3.connect(p)
            tables = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
            conn.close()
            if "jobs" in tables:
                return p
        except Exception:
            pass
    return None


def sync_jobs(db_path: Path):
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    cols = {r["name"] for r in conn.execute("PRAGMA table_info(jobs)")}
    emp_row = conn.execute("SELECT id FROM users ORDER BY id ASC LIMIT 1").fetchone()
    employer_id = emp_row["id"] if emp_row else 1

    existing = {
        (r["title"].strip().lower(), r["company"].strip().lower())
        for r in conn.execute("SELECT title, company FROM jobs")
    }

    added = 0
    now_str = datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S")
    for item in SAMPLE_VACANCIES:
        key = (item["title"].strip().lower(), item["company"].strip().lower())
        if key in existing:
            continue
        payload = {
            "employer_id": employer_id,
            "title": item["title"],
            "company": item["company"],
            "location": item["location"],
            "job_type": item["job_type"],
            "skills_required": item["skills_required"],
            "description": item["description"],
            "is_active": 1,
        }
        if "created_at" in cols:
            payload["created_at"] = now_str

        valid_cols = [c for c in payload if c in cols]
        placeholders = ", ".join("?" for _ in valid_cols)
        col_names = ", ".join(valid_cols)
        conn.execute(
            f"INSERT INTO jobs ({col_names}) VALUES ({placeholders})",
            [payload[c] for c in valid_cols],
        )
        added += 1

    conn.commit()
    total = conn.execute("SELECT COUNT(*) FROM jobs WHERE is_active = 1").fetchone()[0]
    conn.close()
    print(f"DB: {db_path} | Added vacancies: {added} | Total active jobs: {total}")


if __name__ == "__main__":
    db = find_db()
    if not db:
        print("ERROR: No SQLite DB with 'jobs' table found.")
    else:
        sync_jobs(db)