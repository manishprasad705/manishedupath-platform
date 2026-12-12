import base64
import hashlib
import json
import os
import re
import uuid
from datetime import datetime, timedelta
from urllib.parse import quote
import requests
from werkzeug.utils import secure_filename
from config import Config
from database import get_db
from utils.storage import enforce_storage_limit
from utils.cloud_storage import upload_bytes_to_cloud

def is_live_phonepe_configured() -> bool:
    return bool(Config.PHONEPE_MERCHANT_ID and Config.PHONEPE_SALT_KEY)

def generate_x_verify(base64_payload: str, endpoint: str) -> str:
    raw = f"{base64_payload}{endpoint}{Config.PHONEPE_SALT_KEY}"
    sha256_hash = hashlib.sha256(raw.encode("utf-8")).hexdigest()
    return f"{sha256_hash}###{Config.PHONEPE_SALT_INDEX}"

def get_payment_qr_settings(db=None) -> dict:
    db = db or get_db()
    rows = db.execute("SELECT key, value FROM system_settings").fetchall()
    s = {r["key"]: r["value"] for r in rows}
    return {
        "qr_url": s.get("payment_qr_url", Config.DEFAULT_PAYMENT_QR),
        "upi_id": s.get("payment_upi_id", Config.PAYMENT_UPI_ID),
        "upi_alt": s.get("payment_upi_alt", Config.PAYMENT_UPI_ALT),
        "upi_number": s.get("payment_upi_number", Config.PAYMENT_UPI_NUMBER),
        "approval_mode": s.get("payment_approval_mode", Config.PAYMENT_APPROVAL_MODE),
        "platform_name": s.get("platform_name", Config.PLATFORM_NAME),
    }

def build_upi_deep_link(upi_id: str, payee_name: str, amount_inr: float, txn_id: str, note: str = "") -> str:
    tn = note or f"Payment {txn_id}"
    return (
        f"upi://pay?pa={quote(upi_id)}&pn={quote(payee_name)}"
        f"&am={amount_inr:.2f}&cu=INR&tr={quote(txn_id)}&tn={quote(tn[:60])}"
    )

def initiate_phonepe_payment(merchant_txn_id: str, user_id: int, amount_inr: float, callback_path: str, note: str = "") -> dict:
    amount_paise = int(round(amount_inr * 100))
    qr = get_payment_qr_settings()

    if not is_live_phonepe_configured():
        return {
            "mode": "UPI_QR_SCANNER",
            "merchant_txn_id": merchant_txn_id,
            "amount": amount_inr,
            "payment_url": None,
            "qr_url": qr["qr_url"],
            "upi_id": qr["upi_id"],
            "upi_alt": qr["upi_alt"],
            "upi_number": qr["upi_number"],
            "approval_mode": qr["approval_mode"],
            "upi_deep_link": build_upi_deep_link(
                qr["upi_id"], qr["platform_name"], amount_inr, merchant_txn_id, note
            ),
            "message": "Scan the PhonePe / UPI QR code below using any UPI app (PhonePe, GPay, Paytm, BHIM), then enter your 12-digit UTR number to activate your service.",
        }

    endpoint = "/pg/v1/pay"
    payload = {
        "merchantId": Config.PHONEPE_MERCHANT_ID,
        "merchantTransactionId": merchant_txn_id,
        "merchantUserId": f"USER_{user_id}",
        "amount": amount_paise,
        "redirectUrl": f"{Config.APP_BASE_URL}{callback_path}?txn={merchant_txn_id}",
        "redirectMode": "REDIRECT",
        "callbackUrl": f"{Config.APP_BASE_URL}/api/ebooks/phonepe/callback",
        "paymentInstrument": {"type": "PAY_PAGE"},
    }
    b64_payload = base64.b64encode(json.dumps(payload).encode("utf-8")).decode("utf-8")
    x_verify = generate_x_verify(b64_payload, endpoint)

    try:
        resp = requests.post(
            f"{Config.PHONEPE_BASE_URL}{endpoint}",
            json={"request": b64_payload},
            headers={
                "Content-Type": "application/json",
                "X-VERIFY": x_verify,
            },
            timeout=15,
        )
        data = resp.json()
        pay_url = (
            data.get("data", {})
            .get("instrumentResponse", {})
            .get("redirectInfo", {})
            .get("url")
        )
        if data.get("success") and pay_url:
            return {
                "mode": "LIVE_PHONEPE",
                "merchant_txn_id": merchant_txn_id,
                "amount": amount_inr,
                "payment_url": pay_url,
                "qr_url": qr["qr_url"],
                "upi_id": qr["upi_id"],
                "upi_alt": qr["upi_alt"],
                "upi_number": qr["upi_number"],
                "approval_mode": qr["approval_mode"],
                "upi_deep_link": build_upi_deep_link(
                    qr["upi_id"], qr["platform_name"], amount_inr, merchant_txn_id, note
                ),
                "message": "Redirecting to PhonePe Payment Gateway...",
            }
        return {
            "mode": "UPI_QR_SCANNER",
            "merchant_txn_id": merchant_txn_id,
            "amount": amount_inr,
            "payment_url": None,
            "qr_url": qr["qr_url"],
            "upi_id": qr["upi_id"],
            "upi_alt": qr["upi_alt"],
            "upi_number": qr["upi_number"],
            "approval_mode": qr["approval_mode"],
            "upi_deep_link": build_upi_deep_link(
                qr["upi_id"], qr["platform_name"], amount_inr, merchant_txn_id, note
            ),
            "message": data.get("message", "Fallback to UPI QR Scanner."),
        }
    except Exception:
        return {
            "mode": "UPI_QR_SCANNER",
            "merchant_txn_id": merchant_txn_id,
            "amount": amount_inr,
            "payment_url": None,
            "qr_url": qr["qr_url"],
            "upi_id": qr["upi_id"],
            "upi_alt": qr["upi_alt"],
            "upi_number": qr["upi_number"],
            "approval_mode": qr["approval_mode"],
            "upi_deep_link": build_upi_deep_link(
                qr["upi_id"], qr["platform_name"], amount_inr, merchant_txn_id, note
            ),
            "message": "PhonePe QR Scanner active.",
        }

def new_merchant_txn_id(prefix: str = "TXN") -> str:
    return f"{prefix}_{uuid.uuid4().hex[:14].upper()}"

def validate_utr(utr: str) -> str:
    cleaned = re.sub(r"\s+", "", (utr or "").strip()).upper()
    if not re.match(r"^[A-Z0-9]{8,24}$", cleaned):
        return ""
    return cleaned

def save_payment_proof_file(file_storage, txn_id: str):
    """Saves an optional payment screenshot proof; returns (url_or_empty, error_or_none)."""
    if not file_storage or not file_storage.filename:
        return "", None
    ext = os.path.splitext(secure_filename(file_storage.filename))[1].lower()
    if ext not in (".jpg", ".jpeg", ".png", ".webp"):
        return "", "Payment screenshot must be JPG, PNG, or WEBP."
    raw = file_storage.read()
    if len(raw) > 5 * 1024 * 1024:
        return "", "Payment screenshot must be 5 MB or smaller."
    allowed, msg, _ = enforce_storage_limit(additional_bytes=len(raw))
    if not allowed:
        return "", msg

    fname = f"pay_proof_{txn_id}_{datetime.utcnow().strftime('%Y%m%d%H%M%S')}{ext}"
    cloud_res = upload_bytes_to_cloud(f"payments/{fname}", raw, content_type=f"image/{ext.lstrip('.')}")
    if cloud_res.get("ok"):
        return cloud_res["url"], None

    os.makedirs(Config.UPLOAD_FOLDER, exist_ok=True)
    with open(os.path.join(Config.UPLOAD_FOLDER, fname), "wb") as f:
        f.write(raw)
    return f"/uploads/{fname}", None

def activate_transaction_service(db, txn_row, verified_by=None, admin_note: str = ""):
    """Marks a transaction SUCCESS and unlocks the purchased service (subscription or eBook)."""
    db.execute(
        """
        UPDATE transactions
        SET status = 'SUCCESS',
            gateway_ref = CASE WHEN gateway_ref = '' THEN COALESCE(NULLIF(utr_number, ''), ?) ELSE gateway_ref END,
            verified_by = COALESCE(?, verified_by),
            admin_note = CASE WHEN ? != '' THEN ? ELSE admin_note END,
            completed_at = datetime('now')
        WHERE id = ?
        """,
        (f"UPI_{txn_row['merchant_txn_id']}", verified_by, admin_note, admin_note, txn_row["id"]),
    )

    if txn_row["item_type"] == "subscription":
        user_row = db.execute("SELECT subscription_expires_at FROM users WHERE id = ?", (txn_row["user_id"],)).fetchone()
        now = datetime.utcnow()
        base_dt = now
        if user_row and user_row["subscription_expires_at"]:
            try:
                parsed = datetime.strptime(user_row["subscription_expires_at"][:19], "%Y-%m-%d %H:%M:%S")
                if parsed > now:
                    base_dt = parsed
            except ValueError:
                pass
        new_exp = (base_dt + timedelta(days=30)).strftime("%Y-%m-%d %H:%M:%S")
        db.execute(
            "UPDATE users SET subscription_plan = 'monthly_100', subscription_expires_at = ? WHERE id = ?",
            (new_exp, txn_row["user_id"]),
        )
        db.commit()
        return new_exp

    db.commit()
    return None
