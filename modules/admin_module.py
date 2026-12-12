import secrets
import string
from datetime import datetime, timedelta
from flask import Blueprint, request, jsonify, g
from database import get_db
from utils.auth import login_required, hash_password, verify_password, log_activity
from utils.storage import get_storage_status, enforce_storage_limit

MODULE_META = {
    "id": "admin",
    "name": "Admin Dashboard, Analytics, Telegram Link Manager, Coupons & Storage Monitor",
    "version": "1.0.0",
    "prefix": "/api/admin",
}

bp = Blueprint("admin_module", __name__, url_prefix="/api/admin")

@bp.route("/dashboard", methods=["GET"])
@login_required(roles=["admin"])
def dashboard():
    db = get_db()
    users_by_role = {
        r["role"]: r["c"]
        for r in db.execute("SELECT role, COUNT(*) AS c FROM users GROUP BY role").fetchall()
    }
    total_users = sum(users_by_role.values())
    active_premium = db.execute(
        "SELECT COUNT(*) AS c FROM users WHERE subscription_expires_at IS NOT NULL AND subscription_expires_at > datetime('now')"
    ).fetchone()["c"]
    total_revenue = db.execute(
        "SELECT COALESCE(SUM(amount), 0) AS rev FROM transactions WHERE status = 'SUCCESS'"
    ).fetchone()["rev"]
    total_sales = db.execute(
        "SELECT COUNT(*) AS c FROM transactions WHERE status = 'SUCCESS'"
    ).fetchone()["c"]
    pending_payments = db.execute(
        "SELECT COUNT(*) AS c FROM transactions WHERE status = 'PENDING_VERIFICATION'"
    ).fetchone()["c"]
    total_downloads = db.execute("SELECT COUNT(*) AS c FROM downloads").fetchone()["c"]
    total_exams = db.execute("SELECT COUNT(*) AS c FROM neet_attempts").fetchone()["c"]
    total_jobs = db.execute("SELECT COUNT(*) AS c FROM jobs WHERE is_active = 1").fetchone()["c"]
    total_apps = db.execute("SELECT COUNT(*) AS c FROM job_applications").fetchone()["c"]

    recent_transactions = [
        dict(r)
        for r in db.execute(
            """
            SELECT t.*, u.username, u.full_name
            FROM transactions t
            JOIN users u ON u.id = t.user_id
            ORDER BY t.id DESC LIMIT 15
            """
        ).fetchall()
    ]
    recent_downloads = [
        dict(r)
        for r in db.execute(
            """
            SELECT d.id, d.downloaded_at, u.username, e.title AS ebook_title
            FROM downloads d
            JOIN users u ON u.id = d.user_id
            JOIN ebooks e ON e.id = d.ebook_id
            ORDER BY d.id DESC LIMIT 15
            """
        ).fetchall()
    ]
    recent_activity = [
        dict(r)
        for r in db.execute(
            """
            SELECT a.*, u.username
            FROM activity_logs a
            LEFT JOIN users u ON u.id = a.user_id
            ORDER BY a.id DESC LIMIT 25
            """
        ).fetchall()
    ]
    settings = {
        r["key"]: r["value"]
        for r in db.execute("SELECT key, value FROM system_settings").fetchall()
    }
    storage = get_storage_status()

    return jsonify({
        "metrics": {
            "total_users": total_users,
            "users_by_role": users_by_role,
            "active_premium": active_premium,
            "total_revenue": round(float(total_revenue), 2),
            "total_sales": total_sales,
            "pending_payments": pending_payments,
            "total_downloads": total_downloads,
            "total_exams": total_exams,
            "total_jobs": total_jobs,
            "total_applications": total_apps,
        },
        "storage": storage,
        "settings": settings,
        "recent_transactions": recent_transactions,
        "recent_downloads": recent_downloads,
        "recent_activity": recent_activity,
    })

# --- User & Role Management ---

@bp.route("/users", methods=["GET"])
@login_required(roles=["admin"])
def list_users():
    db = get_db()
    rows = db.execute(
        """
        SELECT id, username, email, full_name, role, phone, qualification, is_active,
               subscription_plan, subscription_expires_at, created_at, last_login_at
        FROM users ORDER BY id DESC
        """
    ).fetchall()
    return jsonify({"users": [dict(r) for r in rows]})

@bp.route("/users/<int:user_id>", methods=["PUT"])
@login_required(roles=["admin"])
def update_user(user_id):
    data = request.get_json(silent=True) or {}
    db = get_db()
    target = db.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
    if not target:
        return jsonify({"error": "User not found."}), 404

    role = data.get("role", target["role"])
    if role not in ("student", "employer", "admin"):
        return jsonify({"error": "Invalid role."}), 400
    is_active = int(bool(data.get("is_active", target["is_active"])))

    sub_plan = target["subscription_plan"]
    sub_exp = target["subscription_expires_at"]
    if "grant_days" in data and data["grant_days"] is not None:
        days = int(data["grant_days"])
        if days <= 0:
            sub_plan = "free"
            sub_exp = None
        else:
            sub_plan = "monthly_100" if days >= 30 else "trial"
            sub_exp = (datetime.utcnow() + timedelta(days=days)).strftime("%Y-%m-%d %H:%M:%S")

    db.execute(
        "UPDATE users SET role = ?, is_active = ?, subscription_plan = ?, subscription_expires_at = ? WHERE id = ?",
        (role, is_active, sub_plan, sub_exp, user_id),
    )
    db.commit()
    log_activity(g.current_user["id"], "ADMIN_USER_UPDATE", f"Updated user #{user_id} (role={role}, active={is_active})")
    return jsonify({"message": "User access updated."})

# --- Admin Credentials Update ---

@bp.route("/credentials", methods=["POST"])
@login_required(roles=["admin"])
def update_admin_credentials():
    data = request.get_json(silent=True) or {}
    current_password = data.get("current_password") or ""
    new_username = (data.get("new_username") or "").strip()
    new_password = data.get("new_password") or ""

    db = get_db()
    admin_row = db.execute("SELECT * FROM users WHERE id = ?", (g.current_user["id"],)).fetchone()
    if not verify_password(admin_row["password_hash"], current_password):
        return jsonify({"error": "Current password is incorrect."}), 400

    final_username = new_username if new_username else admin_row["username"]
    if new_username and new_username.lower() != admin_row["username"].lower():
        clash = db.execute("SELECT id FROM users WHERE LOWER(username) = LOWER(?) AND id != ?", (new_username, admin_row["id"])).fetchone()
        if clash:
            return jsonify({"error": "That username is already taken."}), 409

    final_hash = admin_row["password_hash"]
    if new_password:
        if len(new_password) < 6:
            return jsonify({"error": "New password must be at least 6 characters."}), 400
        final_hash = hash_password(new_password)

    db.execute(
        "UPDATE users SET username = ?, password_hash = ? WHERE id = ?",
        (final_username, final_hash, admin_row["id"]),
    )
    db.commit()
    log_activity(g.current_user["id"], "ADMIN_CREDENTIALS_UPDATED", f"Admin credentials updated (username: {final_username})")
    return jsonify({"message": f"Admin credentials updated successfully (Username: {final_username})."})

# --- Telegram Link Manager & eBooks ---

@bp.route("/ebooks", methods=["GET"])
@login_required(roles=["admin"])
def admin_list_ebooks():
    db = get_db()
    rows = db.execute("SELECT * FROM ebooks ORDER BY id DESC").fetchall()
    return jsonify({"ebooks": [dict(r) for r in rows]})

@bp.route("/ebooks", methods=["POST"])
@login_required(roles=["admin"])
def admin_create_ebook():
    data = request.get_json(silent=True) or {}
    title = (data.get("title") or "").strip()
    author = (data.get("author") or "EduPath Faculty").strip()
    category = (data.get("category") or "NEET Prep").strip()
    description = (data.get("description") or "").strip()
    price = float(data.get("price") or 0)
    telegram_link = (data.get("telegram_link") or "").strip()
    file_size_mb = float(data.get("file_size_mb") or 5.0)
    cover_color = (data.get("cover_color") or "#1d4ed8").strip()

    if not title or not telegram_link:
        return jsonify({"error": "Title and Telegram direct file link are required."}), 400
    if not (telegram_link.startswith("http://") or telegram_link.startswith("https://")):
        return jsonify({"error": "Telegram link must be a valid URL starting with https:// (e.g., https://t.me/...)."}), 400

    # Enforce 10 GB Hard Limit!
    allowed, msg, st = enforce_storage_limit(additional_bytes=int(file_size_mb * 1024 * 1024))
    if not allowed:
        return jsonify({"error": msg, "storage": st}), 507

    db = get_db()
    cur = db.execute(
        """
        INSERT INTO ebooks (title, author, category, description, price, telegram_link, file_size_mb, cover_color, uploaded_by)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (title, author, category, description, price, telegram_link, file_size_mb, cover_color, g.current_user["id"]),
    )
    db.commit()
    log_activity(g.current_user["id"], "EBOOK_ADDED", f"Added Telegram resource '{title}' ({file_size_mb} MB)")
    return jsonify({"message": "Telegram resource saved and published to eBook Library.", "id": cur.lastrowid, "storage": get_storage_status()}), 201

@bp.route("/ebooks/<int:ebook_id>", methods=["PUT"])
@login_required(roles=["admin"])
def admin_update_ebook(ebook_id):
    data = request.get_json(silent=True) or {}
    db = get_db()
    book = db.execute("SELECT * FROM ebooks WHERE id = ?", (ebook_id,)).fetchone()
    if not book:
        return jsonify({"error": "Resource not found."}), 404

    db.execute(
        """
        UPDATE ebooks
        SET title = ?, author = ?, category = ?, description = ?, price = ?, telegram_link = ?, file_size_mb = ?, is_active = ?
        WHERE id = ?
        """,
        (
            data.get("title", book["title"]),
            data.get("author", book["author"]),
            data.get("category", book["category"]),
            data.get("description", book["description"]),
            float(data.get("price", book["price"])),
            data.get("telegram_link", book["telegram_link"]),
            float(data.get("file_size_mb", book["file_size_mb"])),
            int(bool(data.get("is_active", book["is_active"]))),
            ebook_id,
        ),
    )
    db.commit()
    return jsonify({"message": "Resource updated.", "storage": get_storage_status()})

@bp.route("/ebooks/<int:ebook_id>", methods=["DELETE"])
@login_required(roles=["admin"])
def admin_delete_ebook(ebook_id):
    db = get_db()
    db.execute("DELETE FROM ebooks WHERE id = ?", (ebook_id,))
    db.commit()
    log_activity(g.current_user["id"], "EBOOK_DELETED", f"Deleted eBook #{ebook_id}")
    return jsonify({"message": "Resource deleted.", "storage": get_storage_status()})

# --- Coupon & Trial Code Generator ---

@bp.route("/coupons", methods=["GET"])
@login_required(roles=["admin"])
def list_coupons():
    db = get_db()
    rows = db.execute("SELECT * FROM coupons ORDER BY id DESC").fetchall()
    return jsonify({"coupons": [dict(r) for r in rows]})

@bp.route("/coupons", methods=["POST"])
@login_required(roles=["admin"])
def create_coupon():
    data = request.get_json(silent=True) or {}
    code = (data.get("code") or "").strip().upper()
    if not code:
        rand_part = "".join(secrets.choice(string.ascii_uppercase + string.digits) for _ in range(6))
        code = f"TRIAL{rand_part}"
    duration_days = int(data.get("duration_days") or 1)
    max_uses = int(data.get("max_uses") or 100)
    if duration_days < 1 or duration_days > 365:
        return jsonify({"error": "Duration must be between 1 and 365 days."}), 400

    db = get_db()
    if db.execute("SELECT id FROM coupons WHERE UPPER(code) = ?", (code,)).fetchone():
        return jsonify({"error": "Coupon code already exists."}), 409

    cur = db.execute(
        "INSERT INTO coupons (code, duration_days, max_uses, created_by) VALUES (?, ?, ?, ?)",
        (code, duration_days, max_uses, g.current_user["id"]),
    )
    db.commit()
    log_activity(g.current_user["id"], "COUPON_CREATED", f"Created coupon {code} ({duration_days} days)")
    row = dict(db.execute("SELECT * FROM coupons WHERE id = ?", (cur.lastrowid,)).fetchone())
    return jsonify({"coupon": row, "message": f"Trial coupon '{code}' created for {duration_days} day(s)."}), 201

@bp.route("/coupons/<int:coupon_id>", methods=["PUT"])
@login_required(roles=["admin"])
def toggle_coupon(coupon_id):
    data = request.get_json(silent=True) or {}
    db = get_db()
    existing = db.execute("SELECT * FROM coupons WHERE id = ?", (coupon_id,)).fetchone()
    if not existing:
        return jsonify({"error": "Coupon not found."}), 404
    is_active = int(bool(data.get("is_active", not existing["is_active"])))
    db.execute("UPDATE coupons SET is_active = ? WHERE id = ?", (is_active, coupon_id))
    db.commit()
    return jsonify({"message": "Coupon status updated."})

@bp.route("/coupons/<int:coupon_id>", methods=["DELETE"])
@login_required(roles=["admin"])
def delete_coupon(coupon_id):
    db = get_db()
    db.execute("DELETE FROM coupons WHERE id = ?", (coupon_id,))
    db.commit()
    return jsonify({"message": "Coupon deleted."})

# --- NEET Question Bank Manager ---

@bp.route("/questions", methods=["GET"])
@login_required(roles=["admin"])
def list_questions():
    db = get_db()
    subject = (request.args.get("subject") or "").strip()
    if subject in ("Physics", "Chemistry", "Math"):
        rows = db.execute("SELECT * FROM neet_questions WHERE subject = ? ORDER BY id DESC", (subject,)).fetchall()
    else:
        rows = db.execute("SELECT * FROM neet_questions ORDER BY id DESC").fetchall()
    return jsonify({"questions": [dict(r) for r in rows]})

@bp.route("/questions", methods=["POST"])
@login_required(roles=["admin"])
def add_question():
    allowed, msg, st = enforce_storage_limit(additional_bytes=4096)
    if not allowed:
        return jsonify({"error": msg, "storage": st}), 507

    data = request.get_json(silent=True) or {}
    subject = (data.get("subject") or "").strip()
    q_text = (data.get("question_text") or "").strip()
    a = (data.get("option_a") or "").strip()
    b = (data.get("option_b") or "").strip()
    c = (data.get("option_c") or "").strip()
    d = (data.get("option_d") or "").strip()
    correct = (data.get("correct_option") or "").strip().upper()
    explanation = (data.get("explanation") or "").strip()

    if subject not in ("Physics", "Chemistry", "Math") or not q_text or not all([a, b, c, d]) or correct not in ("A", "B", "C", "D"):
        return jsonify({"error": "All fields, valid subject (Physics/Chemistry/Math), and correct option (A-D) are required."}), 400

    db = get_db()
    cur = db.execute(
        """
        INSERT INTO neet_questions (subject, question_text, option_a, option_b, option_c, option_d, correct_option, explanation)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (subject, q_text, a, b, c, d, correct, explanation),
    )
    db.commit()
    return jsonify({"message": "Question added to NEET bank.", "id": cur.lastrowid}), 201

@bp.route("/questions/<int:q_id>", methods=["DELETE"])
@login_required(roles=["admin"])
def delete_question(q_id):
    db = get_db()
    db.execute("DELETE FROM neet_questions WHERE id = ?", (q_id,))
    db.commit()
    return jsonify({"message": "Question deleted."})

# --- Storage Monitor (8 GB Alert / 10 GB Hard Limit) & Settings ---

@bp.route("/storage", methods=["GET"])
@login_required(roles=["admin"])
def storage_status():
    return jsonify(get_storage_status())

@bp.route("/storage/simulate", methods=["POST"])
@login_required(roles=["admin"])
def simulate_storage():
    data = request.get_json(silent=True) or {}
    sim_gb = float(data.get("simulated_gb") or 0)
    sim_gb = max(0.0, min(sim_gb, 12.0))
    sim_bytes = int(sim_gb * (1024 ** 3))

    db = get_db()
    db.execute(
        """
        INSERT INTO system_settings (key, value, updated_at)
        VALUES ('simulated_extra_bytes', ?, datetime('now'))
        ON CONFLICT(key) DO UPDATE SET value = excluded.value, updated_at = datetime('now')
        """,
        (str(sim_bytes),),
    )
    db.commit()
    log_activity(g.current_user["id"], "STORAGE_SIMULATION", f"Set simulated storage offset to {sim_gb:.2f} GB")
    return jsonify({"message": f"Storage simulation updated to +{sim_gb:.2f} GB.", "storage": get_storage_status()})

@bp.route("/settings", methods=["PUT"])
@login_required(roles=["admin"])
def update_settings():
    data = request.get_json(silent=True) or {}
    allowed_keys = {
        "auto_logout_on_minimize", "monthly_plan_price", "storage_warning_gb",
        "storage_limit_gb", "platform_name", "owner_name", "owner_title", "copyright_years",
        "payment_upi_id", "payment_upi_alt", "payment_upi_number", "payment_approval_mode",
        "cloud_storage_provider", "cloud_storage_bucket", "cloud_storage_region",
        "cloud_storage_endpoint", "cloud_storage_public_url"
    }
    db = get_db()
    for k, v in data.items():
        if k in allowed_keys:
            db.execute(
                """
                INSERT INTO system_settings (key, value, updated_at)
                VALUES (?, ?, datetime('now'))
                ON CONFLICT(key) DO UPDATE SET value = excluded.value, updated_at = datetime('now')
                """,
                (k, str(v).lower() if isinstance(v, bool) else str(v)),
            )
    db.commit()
    log_activity(g.current_user["id"], "SETTINGS_UPDATED", f"Updated keys: {', '.join(k for k in data if k in allowed_keys)}")
    return jsonify({"message": "System settings updated."})

@bp.route("/modules", methods=["GET"])
@login_required(roles=["admin"])
def registered_modules():
    from modules import REGISTERED_MODULES
    return jsonify({"modules": REGISTERED_MODULES})


# --- Owner Photo Upload for Website Footer ---

@bp.route("/owner-photo", methods=["POST"])
@login_required(roles=["admin"])
def upload_owner_photo():
    import os
    from config import Config
    from werkzeug.utils import secure_filename

    if "photo" not in request.files:
        return jsonify({"error": "No image file provided (field name must be 'photo')."}), 400

    file = request.files["photo"]
    if not file or not file.filename:
        return jsonify({"error": "Please select a photo to upload."}), 400

    ext = os.path.splitext(secure_filename(file.filename))[1].lower()
    if ext not in (".jpg", ".jpeg", ".png", ".webp", ".gif"):
        return jsonify({"error": "Allowed image formats: JPG, PNG, WEBP, GIF."}), 400

    file_bytes = file.read()
    if len(file_bytes) > 5 * 1024 * 1024:
        return jsonify({"error": "Owner photo must be 5 MB or smaller."}), 400

    allowed, msg, st = enforce_storage_limit(additional_bytes=len(file_bytes))
    if not allowed:
        return jsonify({"error": msg, "storage": st}), 507

    os.makedirs(Config.UPLOAD_FOLDER, exist_ok=True)
    # Remove old uploaded owner_photo_* files to keep storage tidy
    for existing_name in os.listdir(Config.UPLOAD_FOLDER):
        if existing_name.startswith("owner_photo_"):
            try:
                os.remove(os.path.join(Config.UPLOAD_FOLDER, existing_name))
            except OSError:
                pass

    ts = datetime.utcnow().strftime("%Y%m%d%H%M%S")
    from utils.cloud_storage import upload_bytes_to_cloud
    out_name = f"owner_photo_{ts}{ext}"
    cloud_res = upload_bytes_to_cloud(f"branding/{out_name}", file_bytes, content_type=f"image/{ext.lstrip('.')}")
    if cloud_res.get("ok"):
        photo_url = cloud_res["url"]
    else:
        out_path = os.path.join(Config.UPLOAD_FOLDER, out_name)
        with open(out_path, "wb") as out_f:
            out_f.write(file_bytes)
        photo_url = f"/uploads/{out_name}"
    db = get_db()
    db.execute(
        """
        INSERT INTO system_settings (key, value, updated_at)
        VALUES ('owner_photo_url', ?, datetime('now'))
        ON CONFLICT(key) DO UPDATE SET value = excluded.value, updated_at = datetime('now')
        """,
        (photo_url,),
    )
    db.commit()
    log_activity(g.current_user["id"], "OWNER_PHOTO_UPDATED", f"Uploaded new footer owner photo: {out_name}")
    return jsonify({
        "message": "Owner photo updated! It is now displayed in the website footer.",
        "owner_photo_url": photo_url,
    })


# --- UPI QR Payment Verification & QR Scanner Upload ---

@bp.route("/payments", methods=["GET"])
@login_required(roles=["admin"])
def list_payments():
    db = get_db()
    rows = db.execute(
        """
        SELECT t.*, u.username, u.full_name, u.email, u.phone, e.title AS ebook_title
        FROM transactions t
        JOIN users u ON u.id = t.user_id
        LEFT JOIN ebooks e ON t.item_type = 'ebook' AND e.id = t.item_id
        ORDER BY
            CASE WHEN t.status = 'PENDING_VERIFICATION' THEN 0 ELSE 1 END,
            t.id DESC
        LIMIT 100
        """
    ).fetchall()
    return jsonify({"payments": [dict(r) for r in rows]})

@bp.route("/payments/<int:txn_row_id>/approve", methods=["POST"])
@login_required(roles=["admin"])
def approve_payment(txn_row_id):
    from utils.phonepe import activate_transaction_service
    data = request.get_json(silent=True) or {}
    note = (data.get("admin_note") or "Verified in PhonePe/ICICI statement").strip()

    db = get_db()
    txn = db.execute("SELECT * FROM transactions WHERE id = ?", (txn_row_id,)).fetchone()
    if not txn:
        return jsonify({"error": "Transaction not found."}), 404
    if txn["status"] == "SUCCESS":
        return jsonify({"message": "This payment is already approved and unlocked."})

    new_exp = activate_transaction_service(db, txn, verified_by=g.current_user["id"], admin_note=note)
    svc_label = f"₹{int(txn['amount'])} Monthly Plan (until {new_exp})" if txn["item_type"] == "subscription" else f"eBook #{txn['item_id']}"
    log_activity(g.current_user["id"], "PAYMENT_APPROVED", f"Approved txn #{txn_row_id} (UTR: {txn['utr_number']}) -> Unlocked {svc_label}")
    return jsonify({"message": f"Payment approved! Service unlocked: {svc_label}."})

@bp.route("/payments/<int:txn_row_id>/reject", methods=["POST"])
@login_required(roles=["admin"])
def reject_payment(txn_row_id):
    data = request.get_json(silent=True) or {}
    note = (data.get("admin_note") or "UTR not matched in bank/PhonePe statement").strip()

    db = get_db()
    txn = db.execute("SELECT * FROM transactions WHERE id = ?", (txn_row_id,)).fetchone()
    if not txn:
        return jsonify({"error": "Transaction not found."}), 404

    db.execute(
        "UPDATE transactions SET status = 'REJECTED', admin_note = ?, verified_by = ?, completed_at = datetime('now') WHERE id = ?",
        (note, g.current_user["id"], txn_row_id),
    )
    db.commit()
    log_activity(g.current_user["id"], "PAYMENT_REJECTED", f"Rejected txn #{txn_row_id} (UTR: {txn['utr_number']}): {note}")
    return jsonify({"message": "Payment marked as REJECTED."})

@bp.route("/payment-qr", methods=["POST"])
@login_required(roles=["admin"])
def upload_payment_qr():
    import os
    from config import Config
    from werkzeug.utils import secure_filename

    if "qr" not in request.files:
        return jsonify({"error": "No QR image provided (field name must be 'qr')."}), 400
    file = request.files["qr"]
    if not file or not file.filename:
        return jsonify({"error": "Please choose a QR image file."}), 400

    ext = os.path.splitext(secure_filename(file.filename))[1].lower()
    if ext not in (".jpg", ".jpeg", ".png", ".webp"):
        return jsonify({"error": "Allowed formats: PNG, JPG, WEBP."}), 400

    raw = file.read()
    if len(raw) > 5 * 1024 * 1024:
        return jsonify({"error": "QR image must be 5 MB or smaller."}), 400

    allowed, msg, st = enforce_storage_limit(additional_bytes=len(raw))
    if not allowed:
        return jsonify({"error": msg, "storage": st}), 507

    os.makedirs(Config.UPLOAD_FOLDER, exist_ok=True)
    for existing_name in os.listdir(Config.UPLOAD_FOLDER):
        if existing_name.startswith("payment_qr_"):
            try:
                os.remove(os.path.join(Config.UPLOAD_FOLDER, existing_name))
            except OSError:
                pass

    from utils.cloud_storage import upload_bytes_to_cloud
    out_name = f"payment_qr_{datetime.utcnow().strftime('%Y%m%d%H%M%S')}{ext}"
    cloud_res = upload_bytes_to_cloud(f"payments/{out_name}", raw, content_type=f"image/{ext.lstrip('.')}")
    if cloud_res.get("ok"):
        qr_url = cloud_res["url"]
    else:
        with open(os.path.join(Config.UPLOAD_FOLDER, out_name), "wb") as f:
            f.write(raw)
        qr_url = f"/uploads/{out_name}"
    db = get_db()
    db.execute(
        """
        INSERT INTO system_settings (key, value, updated_at)
        VALUES ('payment_qr_url', ?, datetime('now'))
        ON CONFLICT(key) DO UPDATE SET value = excluded.value, updated_at = datetime('now')
        """,
        (qr_url,),
    )
    db.commit()
    log_activity(g.current_user["id"], "PAYMENT_QR_UPDATED", f"Updated PhonePe UPI QR image: {out_name}")
    return jsonify({"message": "Payment QR scanner image updated across the website!", "payment_qr_url": qr_url})


# --- 10 GB Free Cloud Storage (Cloudflare R2 / Backblaze B2) Status & Test ---

@bp.route("/cloud-storage", methods=["GET"])
@login_required(roles=["admin"])
def cloud_storage_info():
    from utils.cloud_storage import get_cloud_storage_config
    cfg = get_cloud_storage_config()
    cfg["has_secret_keys"] = bool(Config.CLOUD_STORAGE_ACCESS_KEY and Config.CLOUD_STORAGE_SECRET_KEY)
    cfg["database_mode"] = "EXTERNAL_DB_URL" if Config.DATABASE_URL else f"SQLITE ({Config.DB_PATH})"
    return jsonify({"cloud_storage": cfg})

@bp.route("/cloud-storage/test", methods=["POST"])
@login_required(roles=["admin"])
def cloud_storage_test():
    from utils.cloud_storage import get_cloud_storage_config, upload_bytes_to_cloud
    cfg = get_cloud_storage_config()
    if not cfg["configured"]:
        return jsonify({
            "error": "Cloud storage is not fully configured. Set CLOUD_STORAGE_PROVIDER (r2 or b2), CLOUD_STORAGE_BUCKET, CLOUD_STORAGE_ENDPOINT (or account/region), CLOUD_STORAGE_ACCESS_KEY, and CLOUD_STORAGE_SECRET_KEY in Render Environment / .env."
        }), 400

    probe_bytes = f"ManishEdupath_Platform 10GB storage probe {datetime.utcnow().isoformat()}".encode("utf-8")
    res = upload_bytes_to_cloud("health/render_storage_probe.txt", probe_bytes, content_type="text/plain")
    if not res.get("ok"):
        return jsonify({"error": res.get("error", "Cloud storage test failed.")}), 400

    log_activity(g.current_user["id"], "CLOUD_STORAGE_TEST", f"Verified {cfg['provider'].upper()} bucket '{cfg['bucket']}'")
    return jsonify({
        "message": f"Connected to {cfg['provider_label']} bucket '{cfg['bucket']}' successfully!",
        "probe_url": res.get("url"),
        "cloud_storage": cfg,
    })
