import secrets
from datetime import datetime, timedelta
from functools import wraps
from flask import request, jsonify, g
from werkzeug.security import generate_password_hash, check_password_hash
from database import get_db

def hash_password(password: str) -> str:
    return generate_password_hash(password, method="pbkdf2:sha256")

def verify_password(password_hash: str, password: str) -> bool:
    return check_password_hash(password_hash, password)

def create_session(user_id: int, hours: int = 24) -> str:
    token = secrets.token_urlsafe(32)
    expires_at = (datetime.utcnow() + timedelta(hours=hours)).strftime("%Y-%m-%d %H:%M:%S")
    db = get_db()
    db.execute(
        "INSERT INTO sessions (token, user_id, expires_at, is_valid) VALUES (?, ?, ?, 1)",
        (token, user_id, expires_at),
    )
    db.execute(
        "UPDATE users SET last_login_at = datetime('now') WHERE id = ?",
        (user_id,),
    )
    db.commit()
    return token

def invalidate_session(token: str, reason: str = "manual_logout"):
    if not token:
        return
    db = get_db()
    db.execute(
        "UPDATE sessions SET is_valid = 0, logout_reason = ? WHERE token = ?",
        (reason, token),
    )
    db.commit()

def log_activity(user_id, action: str, details: str = ""):
    db = get_db()
    ip = ""
    try:
        ip = request.remote_addr or ""
    except RuntimeError:
        ip = "system"
    db.execute(
        "INSERT INTO activity_logs (user_id, action, details, ip_address) VALUES (?, ?, ?, ?)",
        (user_id, action, details, ip),
    )
    db.commit()

def has_active_premium(user: dict) -> bool:
    if not user:
        return False
    if user["role"] == "admin":
        return True
    exp = user.get("subscription_expires_at")
    if not exp:
        return False
    try:
        exp_dt = datetime.strptime(exp[:19], "%Y-%m-%d %H:%M:%S")
        return exp_dt > datetime.utcnow()
    except ValueError:
        return False

def get_current_user():
    auth_header = request.headers.get("Authorization", "")
    token = ""
    if auth_header.startswith("Bearer "):
        token = auth_header.split(" ", 1)[1].strip()
    elif request.args.get("token"):
        token = request.args.get("token").strip()
    if not token:
        return None, None

    db = get_db()
    row = db.execute(
        """
        SELECT s.token, s.expires_at, s.is_valid, u.*
        FROM sessions s
        JOIN users u ON u.id = s.user_id
        WHERE s.token = ?
        """,
        (token,),
    ).fetchone()
    if not row or not row["is_valid"] or not row["is_active"]:
        return None, None
    try:
        exp_dt = datetime.strptime(row["expires_at"][:19], "%Y-%m-%d %H:%M:%S")
        if exp_dt <= datetime.utcnow():
            invalidate_session(token, "session_expired")
            return None, None
    except ValueError:
        return None, None

    user = dict(row)
    user.pop("password_hash", None)
    user["is_premium"] = has_active_premium(user)
    return user, token

def login_required(roles=None):
    def decorator(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            user, token = get_current_user()
            if not user:
                return jsonify({"error": "Authentication required or session expired."}), 401
            if roles and user["role"] not in roles:
                return jsonify({"error": f"Access denied. Required role: {', '.join(roles)}."}), 403
            g.current_user = user
            g.auth_token = token
            return fn(*args, **kwargs)
        return wrapper
    return decorator
