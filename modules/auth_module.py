from datetime import datetime, timedelta
from flask import Blueprint, request, jsonify, g
from database import get_db
from config import Config
from utils.auth import (
    hash_password,
    verify_password,
    create_session,
    invalidate_session,
    log_activity,
    login_required,
    has_active_premium,
)
from utils.phonepe import (
    initiate_phonepe_payment,
    new_merchant_txn_id,
    get_payment_qr_settings,
    validate_utr,
    save_payment_proof_file,
    activate_transaction_service,
)

MODULE_META = {
    "id": "auth",
    "name": "Authentication, Profiles & Subscriptions",
    "version": "1.0.0",
    "prefix": "/api/auth",
}

bp = Blueprint("auth_module", __name__, url_prefix="/api/auth")

def _get_security_settings(db):
    rows = db.execute("SELECT key, value FROM system_settings").fetchall()
    settings = {r["key"]: r["value"] for r in rows}
    return {
        "auto_logout_on_minimize": settings.get("auto_logout_on_minimize", "true").lower() == "true",
        "monthly_plan_price": float(settings.get("monthly_plan_price", Config.MONTHLY_PLAN_PRICE)),
        "platform_name": settings.get("platform_name", Config.PLATFORM_NAME),
        "owner_name": settings.get("owner_name", Config.OWNER_NAME),
        "owner_title": settings.get("owner_title", Config.OWNER_TITLE),
        "owner_photo_url": settings.get("owner_photo_url", Config.DEFAULT_OWNER_PHOTO),
        "copyright_years": settings.get("copyright_years", Config.COPYRIGHT_YEARS),
        "payment_qr_url": settings.get("payment_qr_url", Config.DEFAULT_PAYMENT_QR),
        "payment_upi_id": settings.get("payment_upi_id", Config.PAYMENT_UPI_ID),
        "payment_upi_alt": settings.get("payment_upi_alt", Config.PAYMENT_UPI_ALT),
        "payment_upi_number": settings.get("payment_upi_number", Config.PAYMENT_UPI_NUMBER),
        "payment_approval_mode": settings.get("payment_approval_mode", Config.PAYMENT_APPROVAL_MODE),
    }

@bp.route("/settings", methods=["GET"])
def public_settings():
    db = get_db()
    return jsonify(_get_security_settings(db))

@bp.route("/register", methods=["POST"])
def register():
    data = request.get_json(silent=True) or {}
    username = (data.get("username") or "").strip().lower()
    email = (data.get("email") or "").strip().lower()
    password = data.get("password") or ""
    full_name = (data.get("full_name") or "").strip()
    role = (data.get("role") or "student").strip().lower()
    phone = (data.get("phone") or "").strip()
    qualification = (data.get("qualification") or "10+2 (Science - PCB)").strip()
    company_name = (data.get("company_name") or "").strip()

    if role not in ("student", "employer"):
        return jsonify({"error": "Role must be either 'student' or 'employer'."}), 400
    if not username or len(username) < 3:
        return jsonify({"error": "Username must be at least 3 characters."}), 400
    if not email or "@" not in email:
        return jsonify({"error": "Valid email address is required."}), 400
    if len(password) < 6:
        return jsonify({"error": "Password must be at least 6 characters."}), 400
    if not full_name:
        return jsonify({"error": "Full name is required."}), 400

    db = get_db()
    exists = db.execute(
        "SELECT id FROM users WHERE username = ? OR email = ?", (username, email)
    ).fetchone()
    if exists:
        return jsonify({"error": "Username or email is already registered."}), 409

    pw_hash = hash_password(password)
    cur = db.execute(
        """
        INSERT INTO users (username, email, password_hash, full_name, role, phone, qualification, company_name)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (username, email, pw_hash, full_name, role, phone, qualification, company_name),
    )
    user_id = cur.lastrowid
    db.commit()

    token = create_session(user_id)
    log_activity(user_id, "REGISTER", f"New {role} account registered: {username}")

    user_row = dict(db.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone())
    user_row.pop("password_hash", None)
    user_row["is_premium"] = has_active_premium(user_row)

    return jsonify({"token": token, "user": user_row, "settings": _get_security_settings(db)}), 201

@bp.route("/login", methods=["POST"])
def login():
    data = request.get_json(silent=True) or {}
    identifier = (data.get("username") or data.get("identifier") or "").strip()
    password = data.get("password") or ""

    if not identifier or not password:
        return jsonify({"error": "Username/email and password are required."}), 400

    db = get_db()
    row = db.execute(
        "SELECT * FROM users WHERE LOWER(username) = LOWER(?) OR LOWER(email) = LOWER(?)",
        (identifier, identifier),
    ).fetchone()

    if not row or not verify_password(row["password_hash"], password):
        log_activity(None, "LOGIN_FAILED", f"Failed login attempt for '{identifier}'")
        return jsonify({"error": "Invalid username or password."}), 401

    if not row["is_active"]:
        return jsonify({"error": "Account has been suspended by an administrator."}), 403

    token = create_session(row["id"])
    log_activity(row["id"], "LOGIN", f"User logged in ({row['role']})")

    user = dict(row)
    user.pop("password_hash", None)
    user["is_premium"] = has_active_premium(user)

    return jsonify({"token": token, "user": user, "settings": _get_security_settings(db)})

@bp.route("/logout", methods=["POST"])
@login_required()
def logout():
    data = request.get_json(silent=True) or {}
    reason = (data.get("reason") or "manual_logout").strip()
    invalidate_session(g.auth_token, reason=reason)
    log_activity(g.current_user["id"], "LOGOUT", f"Reason: {reason}")
    return jsonify({"message": "Logged out successfully.", "reason": reason})

@bp.route("/me", methods=["GET"])
@login_required()
def me():
    db = get_db()
    return jsonify({"user": g.current_user, "settings": _get_security_settings(db)})

@bp.route("/profile", methods=["PUT"])
@login_required()
def update_profile():
    data = request.get_json(silent=True) or {}
    full_name = (data.get("full_name") or g.current_user["full_name"]).strip()
    phone = (data.get("phone") if data.get("phone") is not None else g.current_user["phone"]).strip()
    qualification = (data.get("qualification") or g.current_user["qualification"]).strip()
    skills = (data.get("skills") if data.get("skills") is not None else g.current_user["skills"]).strip()
    bio = (data.get("bio") if data.get("bio") is not None else g.current_user["bio"]).strip()
    company_name = (data.get("company_name") if data.get("company_name") is not None else g.current_user["company_name"]).strip()

    db = get_db()
    db.execute(
        """
        UPDATE users
        SET full_name = ?, phone = ?, qualification = ?, skills = ?, bio = ?, company_name = ?
        WHERE id = ?
        """,
        (full_name, phone, qualification, skills, bio, company_name, g.current_user["id"]),
    )
    db.commit()
    log_activity(g.current_user["id"], "PROFILE_UPDATE", "Updated user profile")

    updated = dict(db.execute("SELECT * FROM users WHERE id = ?", (g.current_user["id"],)).fetchone())
    updated.pop("password_hash", None)
    updated["is_premium"] = has_active_premium(updated)
    return jsonify({"user": updated, "message": "Profile updated successfully."})

@bp.route("/redeem-coupon", methods=["POST"])
@login_required()
def redeem_coupon():
    data = request.get_json(silent=True) or {}
    code = (data.get("code") or "").strip().upper()
    if not code:
        return jsonify({"error": "Please enter a coupon or trial code."}), 400

    db = get_db()
    coupon = db.execute("SELECT * FROM coupons WHERE UPPER(code) = ?", (code,)).fetchone()
    if not coupon or not coupon["is_active"]:
        return jsonify({"error": "Invalid or inactive coupon code."}), 404
    if coupon["used_count"] >= coupon["max_uses"]:
        return jsonify({"error": "This coupon code has reached its redemption limit."}), 400

    already = db.execute(
        "SELECT id FROM coupon_redemptions WHERE coupon_id = ? AND user_id = ?",
        (coupon["id"], g.current_user["id"]),
    ).fetchone()
    if already:
        return jsonify({"error": "You have already redeemed this coupon code."}), 400

    now = datetime.utcnow()
    current_exp = g.current_user.get("subscription_expires_at")
    base_dt = now
    if current_exp:
        try:
            parsed = datetime.strptime(current_exp[:19], "%Y-%m-%d %H:%M:%S")
            if parsed > now:
                base_dt = parsed
        except ValueError:
            pass

    new_exp_dt = base_dt + timedelta(days=int(coupon["duration_days"]))
    new_exp_str = new_exp_dt.strftime("%Y-%m-%d %H:%M:%S")

    db.execute(
        "INSERT INTO coupon_redemptions (coupon_id, user_id, expires_at) VALUES (?, ?, ?)",
        (coupon["id"], g.current_user["id"], new_exp_str),
    )
    db.execute("UPDATE coupons SET used_count = used_count + 1 WHERE id = ?", (coupon["id"],))
    db.execute(
        "UPDATE users SET subscription_plan = 'trial', subscription_expires_at = ? WHERE id = ?",
        (new_exp_str, g.current_user["id"]),
    )
    db.commit()
    log_activity(
        g.current_user["id"],
        "COUPON_REDEEMED",
        f"Code {code} redeemed for {coupon['duration_days']} day(s). Expires {new_exp_str}",
    )

    updated = dict(db.execute("SELECT * FROM users WHERE id = ?", (g.current_user["id"],)).fetchone())
    updated.pop("password_hash", None)
    updated["is_premium"] = has_active_premium(updated)

    return jsonify({
        "message": f"Trial activated! Free access granted for {coupon['duration_days']} day(s) until {new_exp_str} UTC. Upgrade to the ₹100/month plan anytime before expiry.",
        "user": updated,
    })

@bp.route("/subscribe/initiate", methods=["POST"])
@login_required()
def initiate_subscription():
    db = get_db()
    settings = _get_security_settings(db)
    amount = settings["monthly_plan_price"]
    txn_id = new_merchant_txn_id("SUB")

    db.execute(
        """
        INSERT INTO transactions (merchant_txn_id, user_id, item_type, item_id, amount, gateway, status)
        VALUES (?, ?, 'subscription', NULL, ?, 'PhonePe UPI QR', 'PENDING')
        """,
        (txn_id, g.current_user["id"], amount),
    )
    db.commit()

    pg = initiate_phonepe_payment(
        txn_id, g.current_user["id"], amount, "/subscription-return", note="Monthly Plan Subscription"
    )
    return jsonify({"transaction_id": txn_id, "amount": amount, "phonepe": pg})

@bp.route("/subscribe/verify", methods=["POST"])
@login_required()
def verify_subscription():
    if request.content_type and "multipart/form-data" in request.content_type:
        data = request.form
        proof_file = request.files.get("proof")
    else:
        data = request.get_json(silent=True) or {}
        proof_file = None

    txn_id = (data.get("transaction_id") or "").strip()
    outcome = (data.get("outcome") or "SUBMIT_UPI").strip().upper()
    utr_raw = data.get("utr_number") or ""
    payer_upi = (data.get("payer_upi") or "").strip()

    if not txn_id:
        return jsonify({"error": "Transaction ID is required."}), 400

    db = get_db()
    txn = db.execute(
        "SELECT * FROM transactions WHERE merchant_txn_id = ? AND user_id = ? AND item_type = 'subscription'",
        (txn_id, g.current_user["id"]),
    ).fetchone()
    if not txn:
        return jsonify({"error": "Transaction not found."}), 404

    if outcome == "FAILED":
        db.execute(
            "UPDATE transactions SET status = 'FAILED', completed_at = datetime('now') WHERE id = ?",
            (txn["id"],),
        )
        db.commit()
        return jsonify({"error": "Payment cancelled."}), 400

    utr = validate_utr(utr_raw)
    if not utr:
        return jsonify({"error": "Please enter a valid 12-digit UPI UTR / Reference Number from your PhonePe/GPay/Paytm payment receipt."}), 400

    dup = db.execute(
        "SELECT id FROM transactions WHERE UPPER(utr_number) = ? AND id != ? AND status IN ('PENDING_VERIFICATION', 'SUCCESS')",
        (utr, txn["id"]),
    ).fetchone()
    if dup:
        return jsonify({"error": "This UTR number has already been used for another payment."}), 409

    proof_url, proof_err = save_payment_proof_file(proof_file, txn_id)
    if proof_err:
        return jsonify({"error": proof_err}), 400

    qr_cfg = get_payment_qr_settings(db)
    db.execute(
        "UPDATE transactions SET utr_number = ?, payer_upi = ?, payment_proof_url = ?, gateway_ref = ? WHERE id = ?",
        (utr, payer_upi, proof_url, utr, txn["id"]),
    )

    if qr_cfg["approval_mode"] == "instant_utr":
        new_exp = activate_transaction_service(db, txn, admin_note="Auto-activated on UTR submission")
        log_activity(g.current_user["id"], "SUBSCRIPTION_PURCHASED", f"₹{txn['amount']} plan activated via UPI UTR {utr} until {new_exp}")
        updated = dict(db.execute("SELECT * FROM users WHERE id = ?", (g.current_user["id"],)).fetchone())
        updated.pop("password_hash", None)
        updated["is_premium"] = has_active_premium(updated)
        return jsonify({
            "status": "SUCCESS",
            "message": f"Payment received (UTR: {utr})! Your ₹{int(txn['amount'])}/month All-Access Plan is now ACTIVE until {new_exp} UTC.",
            "user": updated,
        })

    db.execute(
        "UPDATE transactions SET status = 'PENDING_VERIFICATION' WHERE id = ?",
        (txn["id"],),
    )
    db.commit()
    log_activity(g.current_user["id"], "PAYMENT_SUBMITTED", f"Submitted UPI UTR {utr} for ₹{txn['amount']} monthly plan (awaiting Admin approval)")

    updated = dict(db.execute("SELECT * FROM users WHERE id = ?", (g.current_user["id"],)).fetchone())
    updated.pop("password_hash", None)
    updated["is_premium"] = has_active_premium(updated)
    return jsonify({
        "status": "PENDING_VERIFICATION",
        "message": f"Payment submitted (UTR: {utr})! Admin will verify your PhonePe receipt and activate your ₹{int(txn['amount'])}/month plan shortly.",
        "user": updated,
    })

@bp.route("/my-payments", methods=["GET"])
@login_required()
def my_payments():
    db = get_db()
    rows = db.execute(
        """
        SELECT t.id, t.merchant_txn_id, t.item_type, t.item_id, t.amount, t.status,
               t.utr_number, t.payer_upi, t.payment_proof_url, t.admin_note, t.created_at, t.completed_at,
               e.title AS ebook_title
        FROM transactions t
        LEFT JOIN ebooks e ON t.item_type = 'ebook' AND e.id = t.item_id
        WHERE t.user_id = ?
        ORDER BY t.id DESC LIMIT 20
        """,
        (g.current_user["id"],),
    ).fetchall()
    return jsonify({"payments": [dict(r) for r in rows]})
