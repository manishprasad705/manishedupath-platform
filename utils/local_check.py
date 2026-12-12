import os
import platform
import socket
import sys
import time
from datetime import datetime
from config import Config
from database import get_db
from utils.storage import get_storage_status
from utils.phonepe import is_live_phonepe_configured
from utils.cloud_storage import get_cloud_storage_config

SERVER_START_TS = time.time()

def get_lan_ip() -> str:
    """Detect the machine's active LAN/Wi-Fi IPv4 address for local network browsing."""
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.settimeout(0.5)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except Exception:
        try:
            return socket.gethostbyname(socket.gethostname())
        except Exception:
            return "127.0.0.1"

def is_port_free(port: int, host: str = "0.0.0.0") -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        try:
            s.bind((host, port))
            return True
        except OSError:
            return False

def find_available_port(preferred_port: int = 5000, max_tries: int = 20) -> int:
    for p in range(preferred_port, preferred_port + max_tries):
        if is_port_free(p):
            return p
    return preferred_port

def collect_local_check_details(active_port: int = 5000, route_count: int = 0) -> dict:
    db = get_db()
    lan_ip = get_lan_ip()
    hostname = socket.gethostname()

    # Settings
    settings = {
        r["key"]: r["value"]
        for r in db.execute("SELECT key, value FROM system_settings").fetchall()
    }

    # Table counts
    tables = [
        r["name"]
        for r in db.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name"
        ).fetchall()
    ]
    table_counts = {}
    for t in tables:
        table_counts[t] = db.execute(f"SELECT COUNT(*) AS c FROM {t}").fetchone()["c"]

    # Owner photo verification
    owner_photo_url = settings.get("owner_photo_url", Config.DEFAULT_OWNER_PHOTO)
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    photo_disk_path = os.path.join(base_dir, owner_photo_url.lstrip("/"))
    photo_exists = os.path.isfile(photo_disk_path)
    photo_size_kb = round(os.path.getsize(photo_disk_path) / 1024, 1) if photo_exists else 0.0

    # Payment QR verification
    qr_url = settings.get("payment_qr_url", Config.DEFAULT_PAYMENT_QR)
    qr_disk_path = os.path.join(base_dir, qr_url.lstrip("/"))
    qr_exists = os.path.isfile(qr_disk_path)
    qr_size_kb = round(os.path.getsize(qr_disk_path) / 1024, 1) if qr_exists else 0.0

    # Storage status
    storage = get_storage_status()

    # Integrations & Modes
    phonepe_live = is_live_phonepe_configured()
    smtp_live = bool(Config.SMTP_HOST and Config.SMTP_USER)
    ai_live = bool(Config.OPENAI_API_KEY)
    secret_customized = Config.SECRET_KEY != "manishedupath-platform-local-dev-secret-2026"
    flask_env = os.getenv("FLASK_ENV", "development")
    cloud_cfg = get_cloud_storage_config(db)
    on_render = bool(os.getenv("RENDER") or os.getenv("RENDER_EXTERNAL_URL"))

    # Local Browsing URLs
    local_url = f"http://127.0.0.1:{active_port}"
    localhost_url = f"http://localhost:{active_port}"
    lan_url = f"http://{lan_ip}:{active_port}"
    check_url = f"{local_url}/local-check"

    # Pre-deployment & Local Verification Checklist
    checklist = [
        {
            "item": "Relational SQLite Database Initialized (17 Tables)",
            "status": "PASS" if len(tables) >= 17 else "WARN",
            "detail": f"{len(tables)} tables active ({round((os.path.getsize(Config.DB_PATH)/1024), 1) if os.path.exists(Config.DB_PATH) else 0} KB)",
        },
        {
            "item": "NEET Question Bank Preloaded (Physics, Chemistry, Math)",
            "status": "PASS" if table_counts.get("neet_questions", 0) >= 15 else "WARN",
            "detail": f"{table_counts.get('neet_questions', 0)} questions ready",
        },
        {
            "item": "Default Admin Account Active (admin / Manishprasad705)",
            "status": "PASS" if table_counts.get("users", 0) >= 1 else "FAIL",
            "detail": f"{table_counts.get('users', 0)} total user accounts",
        },
        {
            "item": "Owner Photo & 2026-2031 Global Legal Footer Ready",
            "status": "PASS" if photo_exists else "WARN",
            "detail": f"{owner_photo_url} ({photo_size_kb} KB) • © {settings.get('copyright_years', Config.COPYRIGHT_YEARS)}",
        },
        {
            "item": "Storage Monitor (8 GB Alert / 10 GB Hard Limit)",
            "status": "PASS" if not storage["hard_limit_reached"] else "WARN",
            "detail": f"{storage['used_mb']} MB used ({storage['status']}) • Cloud: {cloud_cfg['provider_label']} ({'Connected' if cloud_cfg['configured'] else 'Env Keys Pending'})",
        },
        {
            "item": "Render Web & 10 GB Free Cloud Storage (R2 / B2)",
            "status": "PASS" if cloud_cfg["configured"] else "INFO",
            "detail": (
                f"Active {cloud_cfg['provider_label']} bucket '{cloud_cfg['bucket']}' (10 GB free quota)"
                if cloud_cfg["configured"]
                else "Ready for Render + 10 GB Free Cloudflare R2 / Backblaze B2 (add R2/B2 env vars in Render)"
            ),
        },
        {
            "item": "PhonePe / UPI QR Scanner Payment System",
            "status": "PASS" if qr_exists else "WARN",
            "detail": f"QR Active ({qr_url}, {qr_size_kb} KB) • UPI: {settings.get('payment_upi_id', Config.PAYMENT_UPI_ID)} • Mode: {settings.get('payment_approval_mode', Config.PAYMENT_APPROVAL_MODE)}",
        },
        {
            "item": "Answer Sheet Email Delivery (SMTP)",
            "status": "PASS" if smtp_live else "INFO",
            "detail": f"Live SMTP ({Config.SMTP_HOST})" if smtp_live else "Local Outbox (sent_emails/ folder — add SMTP_* in .env for live email)",
        },
        {
            "item": "AI Chatbot & Career Counselor Engine",
            "status": "PASS" if ai_live else "INFO",
            "detail": f"Live OpenAI ({Config.OPENAI_MODEL})" if ai_live else "Built-in Offline Tutor Active (add OPENAI_API_KEY in .env for live LLM)",
        },
        {
            "item": "Production SECRET_KEY Security",
            "status": "PASS" if secret_customized else "INFO",
            "detail": "Custom secret key set" if secret_customized else "Using local dev key — set a strong SECRET_KEY in .env before deploying live",
        },
    ]

    uptime_sec = int(time.time() - SERVER_START_TS)

    return {
        "status": "OK",
        "checked_at_utc": datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S UTC"),
        "uptime_seconds": uptime_sec,
        "browsing": {
            "protocol": "HTTP/1.1",
            "port": active_port,
            "local_url": local_url,
            "localhost_url": localhost_url,
            "lan_url": lan_url,
            "lan_ip": lan_ip,
            "check_page_url": check_url,
            "health_api_url": f"{local_url}/api/health",
            "hostname": hostname,
            "flask_env": flask_env,
        },
        "environment": {
            "os": f"{platform.system()} {platform.release()}",
            "python_version": sys.version.split()[0],
            "routes_registered": route_count,
            "db_path": Config.DB_PATH,
            "db_size_kb": round(os.path.getsize(Config.DB_PATH) / 1024, 1) if os.path.exists(Config.DB_PATH) else 0.0,
        },
        "branding": {
            "platform_name": settings.get("platform_name", Config.PLATFORM_NAME),
            "owner_name": settings.get("owner_name", Config.OWNER_NAME),
            "owner_title": settings.get("owner_title", Config.OWNER_TITLE),
            "owner_photo_url": owner_photo_url,
            "owner_photo_exists": photo_exists,
            "owner_photo_size_kb": photo_size_kb,
            "copyright_years": settings.get("copyright_years", Config.COPYRIGHT_YEARS),
            "auto_logout_on_minimize": settings.get("auto_logout_on_minimize", "true").lower() == "true",
            "monthly_plan_price": float(settings.get("monthly_plan_price", Config.MONTHLY_PLAN_PRICE)),
        },
        "database_tables": table_counts,
        "total_tables": len(tables),
        "storage": storage,
        "integrations": {
            "phonepe_mode": "LIVE_API" if phonepe_live else f"UPI_QR_SCANNER ({settings.get('payment_approval_mode', Config.PAYMENT_APPROVAL_MODE)})",
            "smtp_mode": "LIVE_SMTP" if smtp_live else "LOCAL_OUTBOX",
            "ai_mode": "OPENAI_LIVE" if ai_live else "BUILT_IN_OFFLINE",
            "cloud_storage_provider": cloud_cfg["provider"],
            "cloud_storage_configured": cloud_cfg["configured"],
            "on_render": on_render,
        },
        "checklist": checklist,
    }
