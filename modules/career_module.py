import json
import requests
from flask import Blueprint, request, jsonify, g
from config import Config
from database import get_db
from utils.auth import login_required, log_activity

MODULE_META = {
    "id": "career",
    "name": "Resume Builder, Naukri-Style Job Portal & AI Career Counseling",
    "version": "1.0.0",
    "prefix": "/api/career",
}

bp = Blueprint("career_module", __name__, url_prefix="/api/career")

RESUME_TEMPLATES = [
    {"id": "classic-free", "name": "Classic Clean", "tier": "free", "accent": "#1e293b", "desc": "Traditional single-column ATS-friendly layout."},
    {"id": "minimal-free", "name": "Minimalist Slate", "tier": "free", "accent": "#334155", "desc": "Crisp typography ideal for freshers and internships."},
    {"id": "executive-pro", "name": "Executive Navy", "tier": "premium", "accent": "#1e3a8a", "desc": "Bold header banner with structured impact highlights."},
    {"id": "modern-split-pro", "name": "Modern Two-Column", "tier": "premium", "accent": "#0f766e", "desc": "Sidebar skill badges paired with timeline experience."},
    {"id": "creative-pro", "name": "Creative Indigo", "tier": "premium", "accent": "#6d28d9", "desc": "High-contrast portfolio layout for tech & creative roles."},
]

@bp.route("/resume", methods=["GET"])
@login_required()
def get_resume():
    db = get_db()
    row = db.execute("SELECT * FROM resumes WHERE user_id = ?", (g.current_user["id"],)).fetchone()
    if row:
        resume_data = json.loads(row["data_json"])
        template_id = row["template_id"]
    else:
        resume_data = {
            "full_name": g.current_user["full_name"],
            "email": g.current_user["email"],
            "phone": g.current_user.get("phone", ""),
            "location": "India",
            "headline": g.current_user.get("qualification", "Aspiring Professional"),
            "summary": g.current_user.get("bio", ""),
            "education": [
                {"degree": g.current_user.get("qualification", "10+2"), "institution": "Senior Secondary School", "year": "2025", "score": "88%"}
            ],
            "experience": [],
            "projects": [],
            "skills": g.current_user.get("skills", "Communication, Problem Solving, MS Excel"),
            "certifications": "",
        }
        template_id = "classic-free"

    return jsonify({
        "template_id": template_id,
        "data": resume_data,
        "templates": RESUME_TEMPLATES,
        "is_premium": g.current_user["is_premium"],
    })

@bp.route("/resume", methods=["PUT"])
@login_required()
def save_resume():
    payload = request.get_json(silent=True) or {}
    template_id = (payload.get("template_id") or "classic-free").strip()
    data = payload.get("data") or {}

    tpl = next((t for t in RESUME_TEMPLATES if t["id"] == template_id), None)
    if not tpl:
        return jsonify({"error": "Invalid resume template selected."}), 400
    if tpl["tier"] == "premium" and not g.current_user["is_premium"]:
        return jsonify({
            "error": "This is a Premium template. Activate a trial coupon or upgrade to the ₹100/month plan to unlock all premium layouts."
        }), 402

    db = get_db()
    db.execute(
        """
        INSERT INTO resumes (user_id, template_id, data_json, updated_at)
        VALUES (?, ?, ?, datetime('now'))
        ON CONFLICT(user_id) DO UPDATE SET
            template_id = excluded.template_id,
            data_json = excluded.data_json,
            updated_at = datetime('now')
        """,
        (g.current_user["id"], template_id, json.dumps(data)),
    )
    db.commit()
    log_activity(g.current_user["id"], "RESUME_SAVED", f"Saved resume with template '{template_id}'")
    return jsonify({"message": "Resume saved successfully.", "template_id": template_id})

# --- Job Board (Naukri.com-style) ---

@bp.route("/jobs", methods=["GET"])
@login_required()
def list_jobs():
    db = get_db()
    q = (request.args.get("q") or "").strip()
    location = (request.args.get("location") or "").strip()
    job_type = (request.args.get("job_type") or "").strip()
    mine = request.args.get("mine") == "1"

    sql = """
        SELECT j.*, u.full_name AS employer_name,
               (SELECT COUNT(*) FROM job_applications ja WHERE ja.job_id = j.id) AS applicant_count
        FROM jobs j
        JOIN users u ON u.id = j.employer_id
        WHERE j.is_active = 1
    """
    params = []
    if mine:
        sql += " AND j.employer_id = ?"
        params.append(g.current_user["id"])
    if q:
        sql += " AND (j.title LIKE ? OR j.company LIKE ? OR j.skills_required LIKE ? OR j.description LIKE ?)"
        like = f"%{q}%"
        params.extend([like, like, like, like])
    if location:
        sql += " AND j.location LIKE ?"
        params.append(f"%{location}%")
    if job_type and job_type != "All":
        sql += " AND j.job_type = ?"
        params.append(job_type)
    sql += " ORDER BY j.id DESC"

    jobs = [dict(r) for r in db.execute(sql, params).fetchall()]
    applied_rows = db.execute(
        "SELECT job_id, status FROM job_applications WHERE user_id = ?", (g.current_user["id"],)
    ).fetchall()
    applied_map = {r["job_id"]: r["status"] for r in applied_rows}

    for j in jobs:
        j["has_applied"] = j["id"] in applied_map
        j["application_status"] = applied_map.get(j["id"])

    return jsonify({"jobs": jobs})

@bp.route("/jobs", methods=["POST"])
@login_required(roles=["employer", "admin"])
def post_job():
    data = request.get_json(silent=True) or {}
    title = (data.get("title") or "").strip()
    company = (data.get("company") or g.current_user.get("company_name") or "").strip()
    location = (data.get("location") or "").strip()
    experience = (data.get("experience") or "0-2 Years").strip()
    salary = (data.get("salary") or "Not Disclosed").strip()
    job_type = (data.get("job_type") or "Full-time").strip()
    skills_required = (data.get("skills_required") or "").strip()
    description = (data.get("description") or "").strip()

    if not title or not company or not location or not description:
        return jsonify({"error": "Job title, company, location, and description are required."}), 400

    db = get_db()
    cur = db.execute(
        """
        INSERT INTO jobs (employer_id, title, company, location, experience, salary, job_type, skills_required, description)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (g.current_user["id"], title, company, location, experience, salary, job_type, skills_required, description),
    )
    job_id = cur.lastrowid
    db.commit()
    log_activity(g.current_user["id"], "JOB_POSTED", f"Posted vacancy '{title}' at {company}")
    return jsonify({"message": "Job vacancy published successfully.", "job_id": job_id}), 201

@bp.route("/jobs/<int:job_id>", methods=["DELETE"])
@login_required(roles=["employer", "admin"])
def delete_job(job_id):
    db = get_db()
    job = db.execute("SELECT * FROM jobs WHERE id = ?", (job_id,)).fetchone()
    if not job:
        return jsonify({"error": "Job not found."}), 404
    if g.current_user["role"] != "admin" and job["employer_id"] != g.current_user["id"]:
        return jsonify({"error": "You can only delete your own job postings."}), 403

    db.execute("UPDATE jobs SET is_active = 0 WHERE id = ?", (job_id,))
    db.commit()
    log_activity(g.current_user["id"], "JOB_DELETED", f"Removed job #{job_id}")
    return jsonify({"message": "Job posting removed."})

@bp.route("/jobs/<int:job_id>/apply", methods=["POST"])
@login_required()
def apply_job(job_id):
    data = request.get_json(silent=True) or {}
    cover_note = (data.get("cover_note") or "").strip()

    db = get_db()
    job = db.execute("SELECT * FROM jobs WHERE id = ? AND is_active = 1", (job_id,)).fetchone()
    if not job:
        return jsonify({"error": "Job vacancy not found."}), 404

    existing = db.execute(
        "SELECT id FROM job_applications WHERE job_id = ? AND user_id = ?",
        (job_id, g.current_user["id"]),
    ).fetchone()
    if existing:
        return jsonify({"error": "You have already applied to this position."}), 400

    res_row = db.execute("SELECT data_json FROM resumes WHERE user_id = ?", (g.current_user["id"],)).fetchone()
    resume_snapshot = res_row["data_json"] if res_row else json.dumps({
        "full_name": g.current_user["full_name"],
        "email": g.current_user["email"],
        "qualification": g.current_user.get("qualification", ""),
        "skills": g.current_user.get("skills", ""),
    })

    db.execute(
        """
        INSERT INTO job_applications (job_id, user_id, cover_note, resume_snapshot_json)
        VALUES (?, ?, ?, ?)
        """,
        (job_id, g.current_user["id"], cover_note, resume_snapshot),
    )
    db.commit()
    log_activity(g.current_user["id"], "JOB_APPLIED", f"Applied to '{job['title']}' at {job['company']}")
    return jsonify({"message": f"Application submitted for {job['title']}!"}), 201

@bp.route("/applications/me", methods=["GET"])
@login_required()
def my_applications():
    db = get_db()
    rows = db.execute(
        """
        SELECT ja.id, ja.job_id, ja.cover_note, ja.status, ja.applied_at,
               j.title, j.company, j.location, j.salary, j.job_type
        FROM job_applications ja
        JOIN jobs j ON j.id = ja.job_id
        WHERE ja.user_id = ?
        ORDER BY ja.id DESC
        """,
        (g.current_user["id"],),
    ).fetchall()
    return jsonify({"applications": [dict(r) for r in rows]})

@bp.route("/jobs/<int:job_id>/applicants", methods=["GET"])
@login_required(roles=["employer", "admin"])
def job_applicants(job_id):
    db = get_db()
    job = db.execute("SELECT * FROM jobs WHERE id = ?", (job_id,)).fetchone()
    if not job:
        return jsonify({"error": "Job not found."}), 404
    if g.current_user["role"] != "admin" and job["employer_id"] != g.current_user["id"]:
        return jsonify({"error": "Unauthorized."}), 403

    rows = db.execute(
        """
        SELECT ja.id, ja.cover_note, ja.status, ja.applied_at, ja.resume_snapshot_json,
               u.full_name, u.email, u.phone, u.qualification, u.skills
        FROM job_applications ja
        JOIN users u ON u.id = ja.user_id
        WHERE ja.job_id = ?
        ORDER BY ja.id DESC
        """,
        (job_id,),
    ).fetchall()
    applicants = []
    for r in rows:
        item = dict(r)
        try:
            item["resume_snapshot"] = json.loads(item.pop("resume_snapshot_json") or "{}")
        except Exception:
            item["resume_snapshot"] = {}
        applicants.append(item)
    return jsonify({"job": dict(job), "applicants": applicants})

@bp.route("/applications/<int:app_id>/status", methods=["PUT"])
@login_required(roles=["employer", "admin"])
def update_application_status(app_id):
    data = request.get_json(silent=True) or {}
    status = (data.get("status") or "").strip()
    if status not in ("Applied", "Shortlisted", "Interview", "Hired", "Rejected"):
        return jsonify({"error": "Invalid application status."}), 400

    db = get_db()
    row = db.execute(
        """
        SELECT ja.id, j.employer_id
        FROM job_applications ja
        JOIN jobs j ON j.id = ja.job_id
        WHERE ja.id = ?
        """,
        (app_id,),
    ).fetchone()
    if not row:
        return jsonify({"error": "Application not found."}), 404
    if g.current_user["role"] != "admin" and row["employer_id"] != g.current_user["id"]:
        return jsonify({"error": "Unauthorized."}), 403

    db.execute("UPDATE job_applications SET status = ? WHERE id = ?", (status, app_id))
    db.commit()
    return jsonify({"message": f"Application status updated to {status}."})

# --- AI Career Counseling Module ---

CAREER_KB = {
    "10+2 (Science - PCB)": [
        {
            "course": "MBBS / BDS (Medicine & Dental Surgery)",
            "duration": "5.5 Years (MBBS) / 5 Years (BDS)",
            "prerequisites": "10+2 with Physics, Chemistry, Biology (min. 50% aggregate) + NEET-UG qualification.",
            "entrance_exams": ["NEET-UG"],
            "career_outcomes": "Doctor, Surgeon, Medical Officer, Specialist (after MD/MS), Hospital Administration.",
            "avg_starting_salary": "₹6 - 12 LPA",
        },
        {
            "course": "B.Pharm (Bachelor of Pharmacy)",
            "duration": "4 Years",
            "prerequisites": "10+2 with PCB or PCM (min. 45-50%).",
            "entrance_exams": ["CUET", "State Pharmacy CETs", "BITSAT"],
            "career_outcomes": "Clinical Pharmacist, Pharmaceutical R&D, Drug Safety Associate, Regulatory Affairs.",
            "avg_starting_salary": "₹3.5 - 6.5 LPA",
        },
        {
            "course": "B.Sc. Biotechnology / Microbiology / Nursing",
            "duration": "3 - 4 Years",
            "prerequisites": "10+2 with Science (PCB).",
            "entrance_exams": ["CUET-UG", "AIIMS Nursing", "State University Tests"],
            "career_outcomes": "Clinical Research Associate, Biochemist, Lab Scientist, Registered Nurse.",
            "avg_starting_salary": "₹3.2 - 6.0 LPA",
        },
    ],
    "10+2 (Science - PCM)": [
        {
            "course": "B.Tech / B.E. (Computer Science, AI, Electronics, Mechanical)",
            "duration": "4 Years",
            "prerequisites": "10+2 with Physics, Chemistry, Mathematics (min. 60-75% depending on institute).",
            "entrance_exams": ["JEE Main", "JEE Advanced", "BITSAT", "VITEEE", "State CETs"],
            "career_outcomes": "Software Engineer, AI/ML Engineer, Systems Architect, Product Engineer.",
            "avg_starting_salary": "₹5 - 16 LPA",
        },
        {
            "course": "BCA / B.Sc. Data Science & Analytics",
            "duration": "3 Years",
            "prerequisites": "10+2 with Mathematics / Computer Science.",
            "entrance_exams": ["CUET-UG", "IPU CET", "Direct Merit"],
            "career_outcomes": "Data Analyst, Full-Stack Developer, Cloud Support Engineer, Business Analyst.",
            "avg_starting_salary": "₹4 - 8 LPA",
        },
        {
            "course": "B.Arch (Architecture) / Commercial Pilot Training",
            "duration": "5 Years (B.Arch) / 18-24 Months (CPL)",
            "prerequisites": "10+2 with Physics & Math + NATA/JEE Paper 2 (for B.Arch) or DGCA Class 1 Medical (for CPL).",
            "entrance_exams": ["NATA", "JEE Main Paper 2", "DGCA Exams"],
            "career_outcomes": "Licensed Architect, Urban Planner, Commercial Airline Pilot.",
            "avg_starting_salary": "₹5 - 18 LPA",
        },
    ],
    "10+2 (Commerce)": [
        {
            "course": "Chartered Accountancy (CA) / B.Com (Hons)",
            "duration": "3 - 4.5 Years",
            "prerequisites": "10+2 in any stream (Commerce strongly recommended).",
            "entrance_exams": ["ICAI CA Foundation", "CUET-UG"],
            "career_outcomes": "Chartered Accountant, Audit Manager, Tax Consultant, Corporate Finance Lead.",
            "avg_starting_salary": "₹7 - 14 LPA",
        },
        {
            "course": "BBA / Integrated MBA (IPM)",
            "duration": "3 Years (BBA) / 5 Years (IPM)",
            "prerequisites": "10+2 with min. 50-60% aggregate.",
            "entrance_exams": ["IPMAT (IIM Indore/Rohtak)", "CUET-UG", "SET"],
            "career_outcomes": "Management Trainee, Marketing Strategist, Operations Analyst, Investment Analyst.",
            "avg_starting_salary": "₹4.5 - 12 LPA",
        },
    ],
    "10+2 (Arts / Humanities)": [
        {
            "course": "Integrated BA LLB (Hons) - Corporate & Constitutional Law",
            "duration": "5 Years",
            "prerequisites": "10+2 in any stream (min. 45%).",
            "entrance_exams": ["CLAT", "AILET", "SLAT"],
            "career_outcomes": "Corporate Lawyer, Legal Counsel, Judicial Services, Policy Analyst.",
            "avg_starting_salary": "₹5 - 14 LPA",
        },
        {
            "course": "BA (Economics / Psychology / Journalism) + Civil Services Prep",
            "duration": "3 Years",
            "prerequisites": "10+2 from a recognized board.",
            "entrance_exams": ["CUET-UG", "UPSC CSE (post-graduation)"],
            "career_outcomes": "IAS/IPS Officer, Economist, UX Researcher, Digital Media Strategist.",
            "avg_starting_salary": "₹4 - 10 LPA",
        },
    ],
    "10th Pass": [
        {
            "course": "Polytechnic Diploma in Engineering (CS, Civil, Mechanical, Electrical)",
            "duration": "3 Years",
            "prerequisites": "Class 10 pass with Science & Mathematics (min. 35-50%).",
            "entrance_exams": ["State Polytechnic CET (JEECUP, DET, etc.)"],
            "career_outcomes": "Junior Engineer (PSU/Railways), Technical Supervisor, Lateral Entry to 2nd Year B.Tech.",
            "avg_starting_salary": "₹2.8 - 5.0 LPA",
        },
        {
            "course": "10+2 Stream Selection (Science PCM / PCB / Commerce / Arts)",
            "duration": "2 Years",
            "prerequisites": "Class 10 Board completion.",
            "entrance_exams": ["Board Admission / Scholarship Tests"],
            "career_outcomes": "Opens pathways to NEET, JEE, CA, CLAT, and premier national universities.",
            "avg_starting_salary": "Foundation Stage",
        },
    ],
    "Graduate / Diploma": [
        {
            "course": "MBA / PGDM (Finance, Analytics, Healthcare, Marketing)",
            "duration": "2 Years",
            "prerequisites": "Bachelor's degree with min. 50%.",
            "entrance_exams": ["CAT", "XAT", "SNAP", "NMAT", "CMAT"],
            "career_outcomes": "Product Manager, Management Consultant, Finance Lead, Operations Head.",
            "avg_starting_salary": "₹8 - 22 LPA",
        },
        {
            "course": "M.Tech / MCA / Full-Stack AI Engineering Specialization",
            "duration": "6 Months - 2 Years",
            "prerequisites": "B.Tech/B.Sc/BCA/Diploma with programming aptitude.",
            "entrance_exams": ["GATE", "NIMCET", "CUET-PG"],
            "career_outcomes": "Senior Software Developer, ML Engineer, Cloud Architect, Research Fellow.",
            "avg_starting_salary": "₹6 - 18 LPA",
        },
    ],
}

@bp.route("/counseling", methods=["POST"])
@login_required()
def career_counseling():
    data = request.get_json(silent=True) or {}
    qualification = (data.get("qualification") or g.current_user.get("qualification") or "10+2 (Science - PCB)").strip()
    interests = (data.get("interests") or "").strip()
    goal = (data.get("goal") or "High-growth career").strip()

    # Select best matching knowledge-base track
    recommendations = CAREER_KB.get(qualification)
    if not recommendations:
        q_low = qualification.lower()
        if "pcb" in q_low or "bio" in q_low or "neet" in q_low:
            recommendations = CAREER_KB["10+2 (Science - PCB)"]
        elif "pcm" in q_low or "math" in q_low or "sci" in q_low:
            recommendations = CAREER_KB["10+2 (Science - PCM)"]
        elif "comm" in q_low:
            recommendations = CAREER_KB["10+2 (Commerce)"]
        elif "art" in q_low or "hum" in q_low:
            recommendations = CAREER_KB["10+2 (Arts / Humanities)"]
        elif "10th" in q_low:
            recommendations = CAREER_KB["10th Pass"]
        else:
            recommendations = CAREER_KB["Graduate / Diploma"]

    ai_advice = (
        f"Based on your qualification ({qualification}) and goal ({goal}), prioritize building strong core fundamentals "
        f"while targeting one primary national entrance exam and one skill-based backup track. "
    )
    if interests:
        ai_advice += f"Because you highlighted interest in '{interests}', consider adding practical certifications and portfolio projects in that domain alongside your degree."

    # Optional live OpenAI enrichment if configured
    if Config.OPENAI_API_KEY:
        try:
            resp = requests.post(
                "https://api.openai.com/v1/chat/completions",
                headers={"Authorization": f"Bearer {Config.OPENAI_API_KEY}", "Content-Type": "application/json"},
                json={
                    "model": Config.OPENAI_MODEL,
                    "messages": [
                        {"role": "system", "content": "You are an expert Indian career counselor. Give concise, actionable advice in 4-5 sentences."},
                        {"role": "user", "content": f"Qualification: {qualification}. Interests: {interests or 'General'}. Goal: {goal}. Recommend a focused career strategy and prerequisites."},
                    ],
                    "max_tokens": 220,
                },
                timeout=12,
            )
            if resp.ok:
                ai_advice = resp.json()["choices"][0]["message"]["content"].strip()
        except Exception:
            pass

    log_activity(g.current_user["id"], "CAREER_COUNSELING", f"Generated counseling for {qualification}")
    return jsonify({
        "qualification": qualification,
        "interests": interests,
        "goal": goal,
        "ai_summary": ai_advice,
        "recommendations": recommendations,
        "action_steps": [
            "Shortlist 2 target courses and verify exact eligibility & cutoffs.",
            "Practice timed mock exams weekly in the NEET / Study Zone module.",
            "Build an ATS-friendly Resume in the Career Hub and apply to starter internships.",
            "Set daily study milestones inside your Private Diary & Alarm Suite.",
        ],
    })
