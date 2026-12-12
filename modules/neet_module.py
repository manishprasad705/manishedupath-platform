import json
import random
from datetime import datetime, timedelta
from flask import Blueprint, request, jsonify, g
from database import get_db
from utils.auth import login_required, invalidate_session, log_activity
from utils.mailer import send_answer_sheet_email

MODULE_META = {
    "id": "neet",
    "name": "NEET Exam Engine (Physics, Chemistry, Math)",
    "version": "1.0.0",
    "prefix": "/api/neet",
}

bp = Blueprint("neet_module", __name__, url_prefix="/api/neet")

EXAM_DURATION_SECONDS = 3 * 60 * 60  # 3 Hours

def _build_answer_sheet_html(user, attempt_row, details):
    rows_html = []
    for idx, d in enumerate(details, 1):
        color = "#15803d" if d["is_correct"] else ("#64748b" if not d["selected_option"] else "#b91c1c")
        status_txt = "Correct (+4)" if d["is_correct"] else ("Unanswered (0)" if not d["selected_option"] else "Wrong (-1)")
        rows_html.append(
            f"<tr>"
            f"<td style='padding:8px;border:1px solid #e2e8f0;'>{idx}</td>"
            f"<td style='padding:8px;border:1px solid #e2e8f0;'>{d['subject']}</td>"
            f"<td style='padding:8px;border:1px solid #e2e8f0;'>{d['question_text']}</td>"
            f"<td style='padding:8px;border:1px solid #e2e8f0;'>{d['selected_option'] or '-'}</td>"
            f"<td style='padding:8px;border:1px solid #e2e8f0;'><b>{d['correct_option']}</b></td>"
            f"<td style='padding:8px;border:1px solid #e2e8f0;color:{color};font-weight:600;'>{status_txt}</td>"
            f"</tr>"
        )
    return f"""
    <html><body style="font-family:Arial,sans-serif;color:#0f172a;padding:24px;">
      <h2>NEET Exam Scorecard &amp; Answer Sheet</h2>
      <p><strong>Candidate:</strong> {user['full_name']} ({user['email']})</p>
      <p><strong>Attempt ID:</strong> #{attempt_row['id']} | <strong>Status:</strong> {attempt_row['status']}</p>
      <p><strong>Score:</strong> {attempt_row['score']} / {attempt_row['max_score']}
         (Correct: {attempt_row['correct_count']}, Wrong: {attempt_row['wrong_count']}, Unanswered: {attempt_row['unanswered_count']})</p>
      <table style="border-collapse:collapse;width:100%;font-size:13px;">
        <thead>
          <tr style="background:#f1f5f9;">
            <th style="padding:8px;border:1px solid #e2e8f0;">#</th>
            <th style="padding:8px;border:1px solid #e2e8f0;">Subject</th>
            <th style="padding:8px;border:1px solid #e2e8f0;">Question</th>
            <th style="padding:8px;border:1px solid #e2e8f0;">Your Ans</th>
            <th style="padding:8px;border:1px solid #e2e8f0;">Correct</th>
            <th style="padding:8px;border:1px solid #e2e8f0;">Result</th>
          </tr>
        </thead>
        <tbody>{''.join(rows_html)}</tbody>
      </table>
    </body></html>
    """

def _fetch_questions_ordered(db, q_ids, include_answers=False):
    if not q_ids:
        return []
    placeholders = ",".join("?" for _ in q_ids)
    rows = db.execute(f"SELECT * FROM neet_questions WHERE id IN ({placeholders})", q_ids).fetchall()
    by_id = {r["id"]: dict(r) for r in rows}
    ordered = []
    for qid in q_ids:
        if qid in by_id:
            item = dict(by_id[qid])
            if not include_answers:
                item.pop("correct_option", None)
                item.pop("explanation", None)
            ordered.append(item)
    return ordered

def _evaluate_attempt(db, attempt_row, user, answers_dict, status="submitted", send_email=True):
    q_ids = json.loads(attempt_row["question_ids_json"])
    questions = _fetch_questions_ordered(db, q_ids, include_answers=True)

    correct = 0
    wrong = 0
    unanswered = 0
    subject_breakdown = {
        "Physics": {"total": 0, "correct": 0, "wrong": 0, "score": 0},
        "Chemistry": {"total": 0, "correct": 0, "wrong": 0, "score": 0},
        "Math": {"total": 0, "correct": 0, "wrong": 0, "score": 0},
    }
    details = []

    for q in questions:
        qid_str = str(q["id"])
        sel = (answers_dict.get(qid_str) or "").strip().upper()
        subj = q["subject"]
        subject_breakdown.setdefault(subj, {"total": 0, "correct": 0, "wrong": 0, "score": 0})
        subject_breakdown[subj]["total"] += 1

        is_correct = False
        if not sel:
            unanswered += 1
        elif sel == q["correct_option"]:
            correct += 1
            is_correct = True
            subject_breakdown[subj]["correct"] += 1
            subject_breakdown[subj]["score"] += 4
        else:
            wrong += 1
            subject_breakdown[subj]["wrong"] += 1
            subject_breakdown[subj]["score"] -= 1

        details.append({
            "id": q["id"],
            "subject": subj,
            "question_text": q["question_text"],
            "option_a": q["option_a"],
            "option_b": q["option_b"],
            "option_c": q["option_c"],
            "option_d": q["option_d"],
            "selected_option": sel or None,
            "correct_option": q["correct_option"],
            "is_correct": is_correct,
            "explanation": q["explanation"],
        })

    score = correct * 4 - wrong
    max_score = len(questions) * 4

    db.execute(
        """
        UPDATE neet_attempts
        SET answers_json = ?, submitted_at = datetime('now'), status = ?,
            score = ?, max_score = ?, correct_count = ?, wrong_count = ?, unanswered_count = ?
        WHERE id = ?
        """,
        (json.dumps(answers_dict), status, score, max_score, correct, wrong, unanswered, attempt_row["id"]),
    )
    db.commit()

    updated = dict(db.execute("SELECT * FROM neet_attempts WHERE id = ?", (attempt_row["id"],)).fetchone())

    email_info = {"sent": False, "message": "Email not requested."}
    if send_email:
        html = _build_answer_sheet_html(user, updated, details)
        email_info = send_answer_sheet_email(user["email"], user["full_name"], updated["id"], html)
        if email_info.get("sent"):
            db.execute("UPDATE neet_attempts SET email_sent = 1 WHERE id = ?", (updated["id"],))
            db.commit()
            updated["email_sent"] = 1

    log_activity(
        user["id"],
        "NEET_SUBMIT",
        f"Attempt #{updated['id']} ({status}) Score: {score}/{max_score}",
    )

    return {
        "attempt": updated,
        "subject_breakdown": subject_breakdown,
        "answer_sheet": details,
        "email_delivery": email_info,
    }

@bp.route("/start", methods=["POST"])
@login_required()
def start_exam():
    data = request.get_json(silent=True) or {}
    per_subject = int(data.get("per_subject", 60))
    per_subject = max(3, min(per_subject, 1000))

    db = get_db()
    # Close any stale expired active attempts
    selected_ids = []
    for subject in ("Physics", "Chemistry", "Biology"):
        rows = db.execute("SELECT id FROM neet_questions WHERE subject = ?", (subject,)).fetchall()
        ids = [r["id"] for r in rows]
        random.shuffle(ids)
        _session_map = {'Physics': 45, 'Chemistry': 45, 'Biology': 90}
        _target_n = _session_map.get(subject, per_subject) if per_subject in (60, 180, 45) else per_subject
        _used = set()
        if 'user_id' in locals():
            import json as _j
            for _pr in db.execute('SELECT question_ids_json FROM neet_attempts WHERE user_id = ? ORDER BY id DESC LIMIT 5', (user_id,)).fetchall():
                try:
                    _used.update(_j.loads(_pr['question_ids_json'] or '[]'))
                except Exception:
                    pass
        _fresh = [qid for qid in ids if qid not in _used]
        _seen = [qid for qid in ids if qid in _used]
        random.shuffle(_fresh)
        random.shuffle(_seen)
        _pool = _fresh + _seen
        selected_ids.extend(_pool[:_target_n])

    if not selected_ids:
        return jsonify({"error": "No NEET questions are available in the question bank."}), 400

    now = datetime.utcnow()
    ends_at = now + timedelta(seconds=EXAM_DURATION_SECONDS)
    cur = db.execute(
        """
        INSERT INTO neet_attempts (user_id, question_ids_json, answers_json, started_at, ends_at, status, max_score)
        VALUES (?, ?, '{}', ?, ?, 'in_progress', ?)
        """,
        (
            g.current_user["id"],
            json.dumps(selected_ids),
            now.strftime("%Y-%m-%d %H:%M:%S"),
            ends_at.strftime("%Y-%m-%d %H:%M:%S"),
            len(selected_ids) * 4,
        ),
    )
    attempt_id = cur.lastrowid
    db.commit()
    log_activity(g.current_user["id"], "NEET_START", f"Started NEET Attempt #{attempt_id} ({len(selected_ids)} Qs)")

    questions = _fetch_questions_ordered(db, selected_ids, include_answers=False)
    return jsonify({
        "attempt_id": attempt_id,
        "started_at": now.strftime("%Y-%m-%d %H:%M:%S"),
        "ends_at": ends_at.strftime("%Y-%m-%d %H:%M:%S"),
        "remaining_seconds": EXAM_DURATION_SECONDS,
        "questions": questions,
        "answers": {},
    }), 201

@bp.route("/active", methods=["GET"])
@login_required()
def get_active_exam():
    db = get_db()
    row = db.execute(
        "SELECT * FROM neet_attempts WHERE user_id = ? AND status = 'in_progress' ORDER BY id DESC LIMIT 1",
        (g.current_user["id"],),
    ).fetchone()
    if not row:
        return jsonify({"active": None})

    ends_dt = datetime.strptime(row["ends_at"][:19], "%Y-%m-%d %H:%M:%S")
    rem = int((ends_dt - datetime.utcnow()).total_seconds())
    if rem <= 0:
        answers = json.loads(row["answers_json"] or "{}")
        result = _evaluate_attempt(db, row, g.current_user, answers, status="auto_submitted", send_email=True)
        return jsonify({"active": None, "auto_submitted_result": result})

    q_ids = json.loads(row["question_ids_json"])
    questions = _fetch_questions_ordered(db, q_ids, include_answers=False)
    return jsonify({
        "active": {
            "attempt_id": row["id"],
            "started_at": row["started_at"],
            "ends_at": row["ends_at"],
            "remaining_seconds": rem,
            "questions": questions,
            "answers": json.loads(row["answers_json"] or "{}"),
        }
    })

@bp.route("/save-answer", methods=["POST"])
@login_required()
def save_answer():
    data = request.get_json(silent=True) or {}
    attempt_id = data.get("attempt_id")
    question_id = str(data.get("question_id") or "")
    selected_option = (data.get("selected_option") or "").strip().upper()

    db = get_db()
    row = db.execute(
        "SELECT * FROM neet_attempts WHERE id = ? AND user_id = ? AND status = 'in_progress'",
        (attempt_id, g.current_user["id"]),
    ).fetchone()
    if not row:
        return jsonify({"error": "Active exam attempt not found."}), 404

    answers = json.loads(row["answers_json"] or "{}")
    if selected_option in ("A", "B", "C", "D"):
        answers[question_id] = selected_option
    else:
        answers.pop(question_id, None)

    db.execute("UPDATE neet_attempts SET answers_json = ? WHERE id = ?", (json.dumps(answers), attempt_id))
    db.commit()
    return jsonify({"saved": True, "answered_count": len(answers)})

@bp.route("/submit", methods=["POST"])
@login_required()
def submit_exam():
    data = request.get_json(silent=True) or {}
    attempt_id = data.get("attempt_id")
    answers = data.get("answers")
    auto_submitted = bool(data.get("auto_submitted", False))
    send_email = bool(data.get("email_answer_sheet", True))

    db = get_db()
    row = db.execute(
        "SELECT * FROM neet_attempts WHERE id = ? AND user_id = ?",
        (attempt_id, g.current_user["id"]),
    ).fetchone()
    if not row:
        return jsonify({"error": "Exam attempt not found."}), 404
    if row["status"] != "in_progress":
        return jsonify({"error": "This exam attempt has already been submitted."}), 400

    final_answers = answers if isinstance(answers, dict) else json.loads(row["answers_json"] or "{}")
    status = "auto_submitted" if auto_submitted else "submitted"
    result = _evaluate_attempt(db, row, g.current_user, final_answers, status=status, send_email=send_email)
    return jsonify(result)

@bp.route("/security-violation", methods=["POST"])
@login_required()
def security_violation():
    data = request.get_json(silent=True) or {}
    attempt_id = data.get("attempt_id")
    violation = (data.get("violation") or "window_minimized_or_copy").strip()

    db = get_db()
    if attempt_id:
        row = db.execute(
            "SELECT * FROM neet_attempts WHERE id = ? AND user_id = ? AND status = 'in_progress'",
            (attempt_id, g.current_user["id"]),
        ).fetchone()
        if row:
            answers = json.loads(row["answers_json"] or "{}")
            _evaluate_attempt(db, row, g.current_user, answers, status="terminated_security", send_email=True)

    log_activity(
        g.current_user["id"],
        "SECURITY_VIOLATION",
        f"NEET Exam security auto-logout triggered: {violation}",
    )
    invalidate_session(g.auth_token, reason=f"neet_security:{violation}")
    return jsonify({
        "logged_out": True,
        "message": f"Security violation detected ({violation}). Exam terminated and session logged out.",
    })

@bp.route("/history", methods=["GET"])
@login_required()
def exam_history():
    db = get_db()
    rows = db.execute(
        """
        SELECT id, started_at, submitted_at, status, score, max_score, correct_count, wrong_count, unanswered_count, email_sent
        FROM neet_attempts
        WHERE user_id = ?
        ORDER BY id DESC LIMIT 20
        """,
        (g.current_user["id"],),
    ).fetchall()
    return jsonify({"attempts": [dict(r) for r in rows]})

@bp.route("/attempt/<int:attempt_id>", methods=["GET"])
@login_required()
def view_attempt(attempt_id):
    db = get_db()
    row = db.execute(
        "SELECT * FROM neet_attempts WHERE id = ? AND (user_id = ? OR ? = 'admin')",
        (attempt_id, g.current_user["id"], g.current_user["role"]),
    ).fetchone()
    if not row:
        return jsonify({"error": "Attempt not found."}), 404
    if row["status"] == "in_progress":
        return jsonify({"error": "Submit the exam first to view the answer sheet."}), 400

    q_ids = json.loads(row["question_ids_json"])
    answers = json.loads(row["answers_json"] or "{}")
    questions = _fetch_questions_ordered(db, q_ids, include_answers=True)
    details = []
    for q in questions:
        sel = (answers.get(str(q["id"])) or "").upper() or None
        details.append({
            **q,
            "selected_option": sel,
            "is_correct": sel == q["correct_option"],
        })
    return jsonify({"attempt": dict(row), "answer_sheet": details})
