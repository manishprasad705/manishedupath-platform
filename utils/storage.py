import os
from config import Config
from database import get_db

def _dir_size_bytes(path: str) -> int:
    total = 0
    if not os.path.exists(path):
        return 0
    for root, _, files in os.walk(path):
        for fname in files:
            fpath = os.path.join(root, fname)
            if os.path.isfile(fpath):
                total += os.path.getsize(fpath)
    return total

def get_storage_status(extra_bytes: int = 0) -> dict:
    db = get_db()
    db_bytes = os.path.getsize(Config.DB_PATH) if os.path.exists(Config.DB_PATH) else 0
    upload_bytes = _dir_size_bytes(Config.UPLOAD_FOLDER)
    email_bytes = _dir_size_bytes(Config.EMAIL_OUTBOX_FOLDER)

    row = db.execute("SELECT COALESCE(SUM(file_size_mb), 0) AS total_mb FROM ebooks WHERE is_active = 1").fetchone()
    tracked_ebooks_bytes = int((row["total_mb"] or 0) * 1024 * 1024)

    sim_row = db.execute("SELECT value FROM system_settings WHERE key = 'simulated_extra_bytes'").fetchone()
    simulated_bytes = int(sim_row["value"]) if sim_row else 0

    warn_row = db.execute("SELECT value FROM system_settings WHERE key = 'storage_warning_gb'").fetchone()
    limit_row = db.execute("SELECT value FROM system_settings WHERE key = 'storage_limit_gb'").fetchone()
    warning_gb = float(warn_row["value"]) if warn_row else Config.STORAGE_WARNING_GB
    limit_gb = float(limit_row["value"]) if limit_row else Config.STORAGE_HARD_LIMIT_GB

    warning_bytes = int(warning_gb * Config.GB_BYTES)
    limit_bytes = int(limit_gb * Config.GB_BYTES)

    actual_disk_bytes = db_bytes + upload_bytes + email_bytes
    total_used_bytes = actual_disk_bytes + tracked_ebooks_bytes + simulated_bytes + int(extra_bytes)
    used_gb = round(total_used_bytes / Config.GB_BYTES, 4)
    pct = round(min(100.0, (total_used_bytes / limit_bytes) * 100.0), 2) if limit_bytes > 0 else 0.0

    hard_limit_reached = total_used_bytes >= limit_bytes
    warning_triggered = total_used_bytes >= warning_bytes

    status = "OK"
    if hard_limit_reached:
        status = "HARD_LIMIT_10GB"
    elif warning_triggered:
        status = "WARNING_8GB"

    if status in ("WARNING_8GB", "HARD_LIMIT_10GB") and extra_bytes == 0:
        existing = db.execute(
            "SELECT id FROM storage_alerts WHERE level = ? AND resolved = 0 LIMIT 1",
            (status,),
        ).fetchone()
        if not existing:
            msg = (
                f"CRITICAL: Storage reached {used_gb:.2f} GB (Hard Limit: {limit_gb:.0f} GB). New uploads are blocked."
                if status == "HARD_LIMIT_10GB"
                else f"ALERT: Storage reached {used_gb:.2f} GB (Warning Threshold: {warning_gb:.0f} GB of {limit_gb:.0f} GB)."
            )
            db.execute(
                "INSERT INTO storage_alerts (level, used_bytes, message, resolved) VALUES (?, ?, ?, 0)",
                (status, total_used_bytes, msg),
            )
            db.commit()
    elif status == "OK" and extra_bytes == 0:
        db.execute("UPDATE storage_alerts SET resolved = 1 WHERE resolved = 0")
        db.commit()

    alerts = [
        dict(r)
        for r in db.execute(
            "SELECT * FROM storage_alerts WHERE resolved = 0 ORDER BY id DESC LIMIT 5"
        ).fetchall()
    ]

    return {
        "status": status,
        "db_bytes": db_bytes,
        "upload_bytes": upload_bytes,
        "tracked_ebooks_bytes": tracked_ebooks_bytes,
        "simulated_bytes": simulated_bytes,
        "total_used_bytes": total_used_bytes,
        "used_gb": used_gb,
        "used_mb": round(total_used_bytes / (1024 * 1024), 2),
        "warning_gb": warning_gb,
        "limit_gb": limit_gb,
        "percent_used": pct,
        "warning_triggered": warning_triggered,
        "hard_limit_reached": hard_limit_reached,
        "active_alerts": alerts,
    }

def enforce_storage_limit(additional_bytes: int = 0):
    st = get_storage_status(extra_bytes=additional_bytes)
    if st["hard_limit_reached"]:
        return (
            False,
            f"Storage hard limit ({st['limit_gb']:.0f} GB) reached ({st['used_gb']:.2f} GB used). Action blocked to prevent overage costs.",
            st,
        )
    return True, "OK", st
