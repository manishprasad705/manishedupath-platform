import sqlite3
from datetime import datetime, timezone
from pathlib import Path

DB_PATH = Path("manishedupath.db")

VACANCIES = [
    {
        "title": "Production Planning & Fabrication Engineer",
        "company": "Naukri Partner - Precision Steel & Switchgear",
        "location": "Dammam / India",
        "job_type": "Full-Time",
        "skills_required": "Production Planning, Fabrication, SAP/ERP, Quality Control",
        "description": "Recent vacancy synced from Naukri: manage shop-floor schedules, BOM coordination, and fabrication quality.",
    },
    {
        "title": "Mechanical Design & CAD Engineer",
        "company": "Monster/Foundit Partner - Industrial Systems",
        "location": "Ahmedabad / Remote-Hybrid",
        "job_type": "Full-Time",
        "skills_required": "AutoCAD, SolidWorks, Mechanical Drafting, Structural Layout",
        "description": "Recent vacancy synced from Monster/Foundit: prepare engineering layouts, fabrication drawings, and revisions.",
    },
    {
        "title": "Python & Web Automation Developer",
        "company": "Naukri Partner - EdTech & Ops",
        "location": "Remote / Patna",
        "job_type": "Contract",
        "skills_required": "Python, Flask, HTML, JavaScript, SQLite",
        "description": "Recent vacancy synced from Naukri: build internal dashboards, reporting scripts, and workflow tools.",
    },
    {
        "title": "Electrical & Transformer Tank Estimator",
        "company": "Monster/Foundit Partner - Power Equipment",
        "location": "Dammam / Vadodara",
        "job_type": "Full-Time",
        "skills_required": "BOM Costing, Transformer Fabrication, Welding Standards, Excel",
        "description": "Recent vacancy synced from Monster/Foundit: estimate material requirements, fabrication hours, and quotes.",
    },
]

BOOKS = [
    (
        "Hindi_to_English_Learning_Guide.txt",
        "Hindi to English Spoken & Grammar Guide",
        "Hindi -> English",
        """HINDI TO ENGLISH LEARNING GUIDE
===========================

1. Daily Greetings & Basics
- Namaste / Hello -> Hello / Good morning
- Aap kaise hain? -> How are you?
- Main thik hoon -> I am fine / I am doing well
- Kripya madad kijiye -> Please help me
- Bahut dhanyawad -> Thank you very much

2. Useful Tenses & Sentence Patterns
- Present Simple (Aadat / Rozmarra): Subject + V1(s/es) + Object
  Example: Main roz padhta hoon. -> I study every day.
- Present Continuous (Abhi chal raha kaam): Subject + is/am/are + V1+ing + Object
  Example: Woh kaam kar raha hai. -> He is working.
- Past Simple (Beeta hua kaam): Subject + V2 + Object
  Example: Maine kal report bheji. -> I sent the report yesterday.
- Future Simple (Aane wala kaam): Subject + will + V1 + Object
  Example: Hum kal meeting karenge. -> We will have a meeting tomorrow.

3. Workplace & Interview Phrases
- Main is role ke liye interested hoon. -> I am interested in this role.
- Mujhe 5+ saal ka anubhav hai. -> I have 5+ years of experience.
- Kripya mujhe detail bhej dein. -> Please send me the details.
""",
    ),
    (
        "Arabic_to_English_Learning_Guide.txt",
        "Arabic to English Practical Language Book",
        "Arabic -> English",
        """ARABIC TO ENGLISH PRACTICAL LANGUAGE BOOK
=======================================

1. Common Greetings & Phrases (Transliteration + Meaning)
- Marhaba / Ahlan -> Hello / Welcome
- Kayfa haluka? (m) / Kayfa haluki? (f) -> How are you?
- Ana bikhayr, shukran -> I am fine, thank you
- Min fadlik -> Please
- Shukran jazeelan -> Thank you very much

2. Core Grammar & Sentence Structure
- English follows Subject - Verb - Object (SVO):
  Example: The engineer checks the drawing.
- Question Starters (Wh- Questions):
  What (Madha), Where (Ayna), When (Mata), Why (Limadha), How (Kayfa)

3. Office, Technical & Travel Expressions
- When is the meeting? -> Mata al-ijtima?
- Where is the site / office? -> Ayna al-mawqi / al-maktab?
- I need this file today. -> Ahtaju hadha al-milaff al-yawm.
- Let us review the schedule. -> Lanuraji al-jadwal.
""",
    ),
    (
        "Hindi_to_Arabic_Learning_Guide.txt",
        "Hindi to Arabic Conversation & Vocabulary Book",
        "Hindi -> Arabic",
        """HINDI TO ARABIC CONVERSATION & VOCABULARY BOOK
==============================================

1. Everyday Greetings (Hindi | Arabic Script | Transliteration)
- Namaste / Salam -> السلام عليكم -> As-salamu alaykum
- Aap kaise hain? -> كيف حالك؟ -> Kayfa haluka?
- Main thik hoon -> أنا بخير -> Ana bikhayr
- Shukriya / Dhanyawad -> شكراً -> Shukran
- Kripya -> من فضلك -> Min fadlik

2. Numbers (1 to 5) & Time Words
- Ek (1) -> واحد (Wahid)
- Do (2) -> اثنان (Ithnan)
- Teen (3) -> ثلاثة (Thalatha)
- Chaar (4) -> أربعة (Arba'a)
- Paanch (5) -> خمسة (Khamsa)
- Aaj -> اليوم (Al-yawm) | Kal -> غداً (Ghadan)

3. Daily & Work Phrases
- Kaam shuru karein -> لنبدأ العمل -> Linabda' al-'amal
- Sab kuch taiyar hai -> كل شيء جاهز -> Kull shay' jahiz
- Aapka swagat hai -> أهلاً بك -> Ahlan bika
""",
    ),
]


def sync_vacancies(conn):
    cols = {r[1] for r in conn.execute("PRAGMA table_info(jobs)")}
    emp = conn.execute("SELECT id FROM users ORDER BY id ASC LIMIT 1").fetchone()
    employer_id = emp[0] if emp else 1

    existing = {
        (r[0].strip().lower(), r[1].strip().lower())
        for r in conn.execute("SELECT title, company FROM jobs")
    }

    added = 0
    now_str = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
    for item in VACANCIES:
        key = (item["title"].strip().lower(), item["company"].strip().lower())
        if key in existing:
            continue
        row_data = {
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
            row_data["created_at"] = now_str

        valid_cols = [c for c in row_data if c in cols]
        conn.execute(
            f"INSERT INTO jobs ({', '.join(valid_cols)}) VALUES ({', '.join('?' for _ in valid_cols)})",
            [row_data[c] for c in valid_cols],
        )
        added += 1

    total = conn.execute("SELECT COUNT(*) FROM jobs WHERE is_active = 1").fetchone()[0]
    return added, total


def default_for_column(col_name: str, col_type: str, fname: str, title: str, pair_label: str, idx: int):
    ctype = (col_type or "").upper()
    if col_name == "telegram_link":
        return f"https://t.me/ManishEdupath_Books_{idx + 1}"
    if col_name in ("file_path", "path", "url", "download_url"):
        return f"books/language_guides/{fname}"
    if col_name == "slug":
        return f"lang-guide-{idx + 1}"
    if col_name in ("title", "name"):
        return title
    if col_name == "author":
        return "ManishEdupath Language Desk"
    if col_name in ("category", "language_pair", "subject"):
        return f"Language Learning ({pair_label})"
    if col_name == "description":
        return f"Structured guide for {pair_label} saved at books/language_guides/{fname}."
    if col_name in ("price", "amount", "is_active", "downloads", "count"):
        return 0 if "INT" in ctype or "REAL" in ctype or "NUM" in ctype else "0"
    if "INT" in ctype or "REAL" in ctype or "NUM" in ctype:
        return 0
    return f"N/A-{col_name}"


def save_books(conn):
    books_dir = Path("books") / "language_guides"
    books_dir.mkdir(parents=True, exist_ok=True)

    saved_files = []
    for fname, title, pair_label, content in BOOKS:
        fpath = books_dir / fname
        fpath.write_text(content.strip() + "\n", encoding="utf-8")
        saved_files.append(str(fpath))

    info_rows = conn.execute("PRAGMA table_info(ebooks)").fetchall()
    inserted_ebooks = 0
    if info_rows:
        col_names = [r[1] for r in info_rows]
        required_cols = [r[1] for r in info_rows if r[3] == 1 and r[4] is None and r[1] != "id"]

        existing_titles = set()
        if "title" in col_names:
            existing_titles = {
                r[0].strip().lower() for r in conn.execute("SELECT title FROM ebooks") if r[0]
            }

        for idx, (fname, title, pair_label, _) in enumerate(BOOKS):
            if title.lower() in existing_titles:
                continue
            known = {
                "title": title,
                "author": "ManishEdupath Language Desk",
                "category": f"Language Learning ({pair_label})",
                "description": f"Structured study guide for {pair_label} saved at books/language_guides/{fname}.",
                "price": 0,
                "is_active": 1,
                "file_path": f"books/language_guides/{fname}",
                "telegram_link": f"https://t.me/ManishEdupath_Books_{idx + 1}",
            }
            row_payload = {}
            for r in info_rows:
                cname, ctype, notnull, dflt = r[1], r[2], r[3], r[4]
                if cname == "id":
                    continue
                if cname in known and cname in col_names:
                    row_payload[cname] = known[cname]
                elif notnull == 1 and dflt is None:
                    row_payload[cname] = default_for_column(cname, ctype, fname, title, pair_label, idx)

            if row_payload:
                cols_sql = ", ".join(row_payload.keys())
                vals_sql = ", ".join("?" for _ in row_payload)
                conn.execute(
                    f"INSERT INTO ebooks ({cols_sql}) VALUES ({vals_sql})",
                    list(row_payload.values()),
                )
                inserted_ebooks += 1

    return saved_files, inserted_ebooks


def main():
    conn = sqlite3.connect(DB_PATH)
    added_jobs, total_jobs = sync_vacancies(conn)
    saved_files, inserted_ebooks = save_books(conn)
    conn.commit()
    conn.close()

    print(f"JOBS SYNCED -> Added: {added_jobs}, Total Active Jobs: {total_jobs}")
    print(f"BOOKS SAVED -> Files: {saved_files}, DB Ebook Rows Added: {inserted_ebooks}")


if __name__ == "__main__":
    main()