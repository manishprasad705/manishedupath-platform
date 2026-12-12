import base64
import json
from flask import Blueprint, request, jsonify, g
from database import get_db
from utils.auth import login_required, log_activity
from utils.phonepe import (
    initiate_phonepe_payment,
    new_merchant_txn_id,
    get_payment_qr_settings,
    validate_utr,
    save_payment_proof_file,
    activate_transaction_service,
)

MODULE_META = {
    "id": "ebooks",
    "name": "eBook Library, Telegram Downloads & PhonePe Gateway",
    "version": "1.0.0",
    "prefix": "/api/ebooks",
}

bp = Blueprint("ebooks_module", __name__, url_prefix="/api/ebooks")

@bp.route("", methods=["GET"])
@login_required()
def list_ebooks():
    db = get_db()
    category = (request.args.get("category") or "").strip()
    search = (request.args.get("q") or "").strip()

    query = "SELECT * FROM ebooks WHERE is_active = 1"
    params = []
    if category and category != "All":
        query += " AND category = ?"
        params.append(category)
    if search:
        query += " AND (title LIKE ? OR author LIKE ? OR description LIKE ?)"
        like = f"%{search}%"
        params.extend([like, like, like])
    query += " ORDER BY id DESC"

    books = [dict(r) for r in db.execute(query, params).fetchall()]
    purchased_rows = db.execute(
        "SELECT item_id, status FROM transactions WHERE user_id = ? AND item_type = 'ebook' AND status IN ('SUCCESS', 'PENDING_VERIFICATION')",
        (g.current_user["id"],),
    ).fetchall()
    purchased_ids = {r["item_id"] for r in purchased_rows if r["status"] == "SUCCESS"}
    pending_ids = {r["item_id"] for r in purchased_rows if r["status"] == "PENDING_VERIFICATION"}

    for b in books:
        is_free = float(b["price"]) <= 0
        is_purchased = b["id"] in purchased_ids
        is_pending = b["id"] in pending_ids
        is_unlocked = is_free or is_purchased or g.current_user["is_premium"]
        b["is_purchased"] = is_purchased
        b["is_pending_verification"] = is_pending and not is_unlocked
        b["is_unlocked"] = is_unlocked
        if not is_unlocked:
            b["telegram_link"] = None  # Protect download link until purchased/unlocked

    return jsonify({"ebooks": books})

@bp.route("/<int:ebook_id>/purchase/initiate", methods=["POST"])
@login_required()
def initiate_ebook_purchase(ebook_id):
    db = get_db()
    book = db.execute("SELECT * FROM ebooks WHERE id = ? AND is_active = 1", (ebook_id,)).fetchone()
    if not book:
        return jsonify({"error": "eBook not found."}), 404
    if float(book["price"]) <= 0:
        return jsonify({"error": "This eBook is already free to download."}), 400

    txn_id = new_merchant_txn_id("EBK")
    db.execute(
        """
        INSERT INTO transactions (merchant_txn_id, user_id, item_type, item_id, amount, gateway, status)
        VALUES (?, ?, 'ebook', ?, ?, 'PhonePe UPI QR', 'PENDING')
        """,
        (txn_id, g.current_user["id"], ebook_id, float(book["price"])),
    )
    db.commit()

    pg = initiate_phonepe_payment(
        txn_id, g.current_user["id"], float(book["price"]), "/ebook-payment-return", note=f"eBook: {book['title']}"
    )
    return jsonify({
        "transaction_id": txn_id,
        "ebook": {"id": book["id"], "title": book["title"], "price": book["price"]},
        "phonepe": pg,
    })

@bp.route("/purchase/verify", methods=["POST"])
@login_required()
def verify_ebook_purchase():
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
        "SELECT * FROM transactions WHERE merchant_txn_id = ? AND user_id = ? AND item_type = 'ebook'",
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
        activate_transaction_service(db, txn, admin_note="Auto-activated on UTR submission")
        log_activity(g.current_user["id"], "EBOOK_PURCHASED", f"Purchased eBook #{txn['item_id']} via UPI UTR {utr} (₹{txn['amount']})")
        return jsonify({
            "status": "SUCCESS",
            "message": f"Payment confirmed (UTR: {utr})! Your eBook is now unlocked for download.",
            "ebook_id": txn["item_id"],
        })

    db.execute(
        "UPDATE transactions SET status = 'PENDING_VERIFICATION' WHERE id = ?",
        (txn["id"],),
    )
    db.commit()
    log_activity(g.current_user["id"], "PAYMENT_SUBMITTED", f"Submitted UPI UTR {utr} for eBook #{txn['item_id']} (₹{txn['amount']})")
    return jsonify({
        "status": "PENDING_VERIFICATION",
        "message": f"Payment submitted (UTR: {utr})! Admin will verify your payment and unlock this eBook shortly.",
        "ebook_id": txn["item_id"],
    })

@bp.route("/phonepe/callback", methods=["POST"])
def phonepe_webhook():
    payload = request.get_json(silent=True) or {}
    encoded = payload.get("response", "")
    if not encoded:
        return jsonify({"status": "ignored"}), 400
    try:
        decoded = json.loads(base64.b64decode(encoded).decode("utf-8"))
        txn_id = decoded.get("data", {}).get("merchantTransactionId")
        code = decoded.get("code")
        if txn_id:
            db = get_db()
            new_status = "SUCCESS" if code == "PAYMENT_SUCCESS" else "FAILED"
            db.execute(
                "UPDATE transactions SET status = ?, gateway_ref = ?, completed_at = datetime('now') WHERE merchant_txn_id = ?",
                (new_status, decoded.get("data", {}).get("transactionId", ""), txn_id),
            )
            db.commit()
    except Exception:
        return jsonify({"status": "parse_error"}), 400
    return jsonify({"status": "ok"})

@bp.route("/<int:ebook_id>/download", methods=["POST"])
@login_required()
def download_ebook(ebook_id):
    db = get_db()
    book = db.execute("SELECT * FROM ebooks WHERE id = ? AND is_active = 1", (ebook_id,)).fetchone()
    if not book:
        return jsonify({"error": "eBook not found."}), 404

    purchased = db.execute(
        "SELECT id FROM transactions WHERE user_id = ? AND item_type = 'ebook' AND item_id = ? AND status = 'SUCCESS'",
        (g.current_user["id"], ebook_id),
    ).fetchone()

    if float(book["price"]) > 0 and not purchased and not g.current_user["is_premium"]:
        return jsonify({"error": "Please purchase this eBook via PhonePe or activate a subscription to download."}), 402

    db.execute("INSERT INTO downloads (user_id, ebook_id) VALUES (?, ?)", (g.current_user["id"], ebook_id))
    db.execute("UPDATE ebooks SET download_count = download_count + 1 WHERE id = ?", (ebook_id,))
    db.commit()
    log_activity(g.current_user["id"], "EBOOK_DOWNLOAD", f"Downloaded '{book['title']}'")

    return jsonify({
        "title": book["title"],
        "download_url": book["telegram_link"],
        "message": "Download link unlocked and tracked.",
    })
