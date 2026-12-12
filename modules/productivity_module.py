import requests
from flask import Blueprint, request, jsonify, g
from config import Config
from database import get_db
from utils.auth import login_required

MODULE_META = {
    "id": "productivity",
    "name": "Productivity Suite (Diary, Reminders, Alarms, Calculator, AI Chatbot)",
    "version": "1.0.0",
    "prefix": "/api/productivity",
}

bp = Blueprint("productivity_module", __name__, url_prefix="/api/productivity")

# --- Private Diary with Reminders ---

@bp.route("/diary", methods=["GET"])
@login_required()
def list_diary():
    db = get_db()
    rows = db.execute(
        "SELECT * FROM diary_entries WHERE user_id = ? ORDER BY id DESC",
        (g.current_user["id"],),
    ).fetchall()
    return jsonify({"entries": [dict(r) for r in rows]})

@bp.route("/diary", methods=["POST"])
@login_required()
def create_diary():
    data = request.get_json(silent=True) or {}
    title = (data.get("title") or "").strip()
    content = (data.get("content") or "").strip()
    mood = (data.get("mood") or "Focused").strip()
    reminder_at = (data.get("reminder_at") or "").strip() or None

    if not title or not content:
        return jsonify({"error": "Diary title and content are required."}), 400

    db = get_db()
    cur = db.execute(
        """
        INSERT INTO diary_entries (user_id, title, content, mood, reminder_at)
        VALUES (?, ?, ?, ?, ?)
        """,
        (g.current_user["id"], title, content, mood, reminder_at),
    )
    entry_id = cur.lastrowid
    db.commit()
    row = dict(db.execute("SELECT * FROM diary_entries WHERE id = ?", (entry_id,)).fetchone())
    return jsonify({"entry": row, "message": "Diary note saved privately."}), 201

@bp.route("/diary/<int:entry_id>", methods=["PUT"])
@login_required()
def update_diary(entry_id):
    data = request.get_json(silent=True) or {}
    db = get_db()
    existing = db.execute(
        "SELECT * FROM diary_entries WHERE id = ? AND user_id = ?",
        (entry_id, g.current_user["id"]),
    ).fetchone()
    if not existing:
        return jsonify({"error": "Diary entry not found."}), 404

    title = (data.get("title") if data.get("title") is not None else existing["title"]).strip()
    content = (data.get("content") if data.get("content") is not None else existing["content"]).strip()
    mood = (data.get("mood") if data.get("mood") is not None else existing["mood"]).strip()
    reminder_at = data.get("reminder_at") if "reminder_at" in data else existing["reminder_at"]
    reminder_done = int(data.get("reminder_done")) if "reminder_done" in data else existing["reminder_done"]

    db.execute(
        """
        UPDATE diary_entries
        SET title = ?, content = ?, mood = ?, reminder_at = ?, reminder_done = ?, updated_at = datetime('now')
        WHERE id = ?
        """,
        (title, content, mood, reminder_at or None, reminder_done, entry_id),
    )
    db.commit()
    return jsonify({"message": "Diary entry updated."})

@bp.route("/diary/<int:entry_id>", methods=["DELETE"])
@login_required()
def delete_diary(entry_id):
    db = get_db()
    db.execute("DELETE FROM diary_entries WHERE id = ? AND user_id = ?", (entry_id, g.current_user["id"]))
    db.commit()
    return jsonify({"message": "Diary entry deleted."})

# --- Alarm System ---

@bp.route("/alarms", methods=["GET"])
@login_required()
def list_alarms():
    db = get_db()
    rows = db.execute(
        "SELECT * FROM alarms WHERE user_id = ? ORDER BY alarm_time ASC",
        (g.current_user["id"],),
    ).fetchall()
    return jsonify({"alarms": [dict(r) for r in rows]})

@bp.route("/alarms", methods=["POST"])
@login_required()
def create_alarm():
    data = request.get_json(silent=True) or {}
    label = (data.get("label") or "Study Session Alarm").strip()
    alarm_time = (data.get("alarm_time") or "").strip()
    if len(alarm_time) != 5 or ":" not in alarm_time:
        return jsonify({"error": "Alarm time must be in HH:MM (24-hour) format."}), 400

    db = get_db()
    cur = db.execute(
        "INSERT INTO alarms (user_id, label, alarm_time, enabled) VALUES (?, ?, ?, 1)",
        (g.current_user["id"], label, alarm_time),
    )
    db.commit()
    row = dict(db.execute("SELECT * FROM alarms WHERE id = ?", (cur.lastrowid,)).fetchone())
    return jsonify({"alarm": row, "message": "Alarm created."}), 201

@bp.route("/alarms/<int:alarm_id>", methods=["PUT"])
@login_required()
def toggle_alarm(alarm_id):
    data = request.get_json(silent=True) or {}
    db = get_db()
    existing = db.execute("SELECT * FROM alarms WHERE id = ? AND user_id = ?", (alarm_id, g.current_user["id"])).fetchone()
    if not existing:
        return jsonify({"error": "Alarm not found."}), 404
    enabled = int(bool(data.get("enabled", not existing["enabled"])))
    db.execute("UPDATE alarms SET enabled = ? WHERE id = ?", (enabled, alarm_id))
    db.commit()
    return jsonify({"message": "Alarm updated.", "enabled": enabled})

@bp.route("/alarms/<int:alarm_id>", methods=["DELETE"])
@login_required()
def delete_alarm(alarm_id):
    db = get_db()
    db.execute("DELETE FROM alarms WHERE id = ? AND user_id = ?", (alarm_id, g.current_user["id"]))
    db.commit()
    return jsonify({"message": "Alarm removed."})

# --- Embedded AI Chatbot ---

def _local_ai_reply(message: str, user: dict) -> str:
    msg = message.lower()
    if any(k in msg for k in ["neet", "physics", "chemistry", "exam", "timer", "marking"]):
        return (
            "For NEET preparation: focus on NCERT line-by-line revision, practice timed 3-hour papers (+4 for correct, -1 for incorrect), "
            "and review every wrong answer from your Answer Sheet. Remember: in the NEET Exam module here, minimizing the browser window "
            "or attempting to copy questions triggers an automatic security logout."
        )
    if any(k in msg for k in ["resume", "cv", "template", "job", "naukri", "apply"]):
        return (
            "To stand out on the Job Board: keep your resume to 1 page, highlight measurable outcomes, match keywords from the job card, "
            "and save your resume in the Resume Builder first so your latest profile is automatically attached when you apply. "
            "Free templates are available to everyone, while Executive & Modern Two-Column layouts unlock with a trial coupon or the ₹100/month plan."
        )
    if any(k in msg for k in ["career", "10+2", "12th", "course", "mbbs", "btech", "college"]):
        return (
            "After 10+2, your optimal track depends on your stream: PCB students can target MBBS/BDS (NEET-UG), B.Pharm, or Biotechnology; "
            "PCM students can pursue B.Tech (JEE/CET), BCA/Data Science, or Architecture; Commerce/Arts students excel in CA, IPM/BBA, and CLAT Law. "
            "Open the 'AI Career Counselor' tab in the Career section for a full prerequisite breakdown!"
        )
    if any(k in msg for k in ["ebook", "telegram", "phonepe", "pay", "coupon", "trial", "subscription", "100"]):
        return (
            "You can browse free and paid study guides in the eBook Library. Paid eBooks can be unlocked via PhonePe Checkout, OR you can activate "
            "a trial coupon (try 'FREE1DAY' or ask Admin for a custom code) or subscribe to the ₹100/month plan to unlock all eBooks and Premium Resume templates."
        )
    if any(k in msg for k in ["formula", "ohm", "newton", "quadratic", "derivative", "ph"]):
        return (
            "Quick Formula Sheet:\n"
            "• Ohm's Law: V = I·R | Power: P = V·I = I²R\n"
            "• Kinematics: v = u + at, s = ut + ½at², v² = u² + 2as\n"
            "• pH = -log₁₀[H⁺] | Ideal Gas: PV = nRT\n"
            "• Quadratic roots: x = (-b ± √(b² - 4ac)) / 2a | d/dx(sin x) = cos x\n"
            "You can also use the Scientific Calculator right next to this chat!"
        )
    if any(k in msg for k in ["hello", "hi", "hey", "namaste"]):
        return (
            f"Hi {user['full_name']}! I'm your ManishEdupath_Platform AI Assistant. Ask me about NEET Physics/Chemistry/Math concepts, "
            "10+2 career roadmaps, resume tips, formulas, or how to use any module on this platform."
        )
    return (
        f"Great question, {user['full_name']}! Here's a focused way to approach '{message[:80]}': "
        "break the topic into core definitions, key formulas/prerequisites, and 5 practice applications. "
        "Tip: You can connect an OpenAI API key in `.env` (`OPENAI_API_KEY`) whenever you deploy to unlock full live LLM responses, "
        "while this built-in tutor works offline locally for NEET, Career, Resume, and Formula queries."
    )

@bp.route("/chatbot", methods=["POST"])
@login_required()
def chatbot():
    data = request.get_json(silent=True) or {}
    message = (data.get("message") or "").strip()
    if not message:
        return jsonify({"error": "Message cannot be empty."}), 400

    reply = None
    source = "local_engine"

    if Config.OPENAI_API_KEY:
        try:
            resp = requests.post(
                "https://api.openai.com/v1/chat/completions",
                headers={"Authorization": f"Bearer {Config.OPENAI_API_KEY}", "Content-Type": "application/json"},
                json={
                    "model": Config.OPENAI_MODEL,
                    "messages": [
                        {
                            "role": "system",
                            "content": "You are ManishEdupath_Platform's embedded AI study & career assistant. Answer concisely and clearly.",
                        },
                        {"role": "user", "content": message},
                    ],
                    "max_tokens": 350,
                },
                timeout=15,
            )
            if resp.ok:
                reply = resp.json()["choices"][0]["message"]["content"].strip()
                source = "openai_live"
        except Exception:
            reply = None

    if not reply:
        reply = _local_ai_reply(message, g.current_user)

    return jsonify({"reply": reply, "source": source})
