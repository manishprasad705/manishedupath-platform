import os
from dotenv import load_dotenv

load_dotenv()

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

class Config:
    SECRET_KEY = os.getenv("SECRET_KEY", "manishedupath-platform-local-dev-secret-2026")
    DB_PATH = os.getenv("DB_PATH", os.path.join(BASE_DIR, "manishedupath.db"))
    DATABASE_URL = os.getenv("DATABASE_URL", "").strip()
    UPLOAD_FOLDER = os.path.join(BASE_DIR, "uploads")
    EMAIL_OUTBOX_FOLDER = os.path.join(BASE_DIR, "sent_emails")

    PLATFORM_NAME = os.getenv("PLATFORM_NAME", "ManishEdupath_Platform")
    OWNER_NAME = os.getenv("OWNER_NAME", "Manish Kumar Raman")
    OWNER_TITLE = os.getenv("OWNER_TITLE", "Founder & Owner")
    COPYRIGHT_YEARS = os.getenv("COPYRIGHT_YEARS", "2026-2031")
    DEFAULT_OWNER_PHOTO = "/static/img/owner-photo.jpg"
    DEFAULT_PAYMENT_QR = "/static/img/payment-qr.png"
    PAYMENT_UPI_ID = os.getenv("PAYMENT_UPI_ID", "9060196522-2@ibl").strip()
    PAYMENT_UPI_ALT = os.getenv("PAYMENT_UPI_ALT", "9060196522-2@ybl").strip()
    PAYMENT_UPI_NUMBER = os.getenv("PAYMENT_UPI_NUMBER", "9060196522").strip()
    PAYMENT_APPROVAL_MODE = os.getenv("PAYMENT_APPROVAL_MODE", "admin_approval").strip()

    # Cloudflare R2 / Backblaze B2 (10 GB Free Storage)
    CLOUD_STORAGE_PROVIDER = os.getenv("CLOUD_STORAGE_PROVIDER", "local").strip().lower()
    CLOUD_STORAGE_BUCKET = os.getenv("CLOUD_STORAGE_BUCKET", "").strip()
    CLOUD_STORAGE_REGION = os.getenv("CLOUD_STORAGE_REGION", "auto").strip()
    CLOUD_STORAGE_ENDPOINT = os.getenv("CLOUD_STORAGE_ENDPOINT", "").strip()
    CLOUDFLARE_ACCOUNT_ID = os.getenv("CLOUDFLARE_ACCOUNT_ID", "").strip()
    CLOUD_STORAGE_PUBLIC_URL = os.getenv("CLOUD_STORAGE_PUBLIC_URL", "").strip()
    CLOUD_STORAGE_ACCESS_KEY = os.getenv("CLOUD_STORAGE_ACCESS_KEY", "").strip()
    CLOUD_STORAGE_SECRET_KEY = os.getenv("CLOUD_STORAGE_SECRET_KEY", "").strip()

    MONTHLY_PLAN_PRICE = float(os.getenv("MONTHLY_PLAN_PRICE", "100"))
    STORAGE_WARNING_GB = float(os.getenv("STORAGE_WARNING_GB", "8"))
    STORAGE_HARD_LIMIT_GB = float(os.getenv("STORAGE_HARD_LIMIT_GB", "10"))
    GB_BYTES = 1024 ** 3

    # PhonePe Payment Gateway Configuration
    PHONEPE_MERCHANT_ID = os.getenv("PHONEPE_MERCHANT_ID", "").strip()
    PHONEPE_SALT_KEY = os.getenv("PHONEPE_SALT_KEY", "").strip()
    PHONEPE_SALT_INDEX = os.getenv("PHONEPE_SALT_INDEX", "1").strip()
    PHONEPE_BASE_URL = os.getenv(
        "PHONEPE_BASE_URL", "https://api-preprod.phonepe.com/apis/pg-sandbox"
    ).strip()
    APP_BASE_URL = os.getenv("APP_BASE_URL", "http://127.0.0.1:5000").rstrip("/")

    # SMTP Configuration
    SMTP_HOST = os.getenv("SMTP_HOST", "").strip()
    SMTP_PORT = int(os.getenv("SMTP_PORT", "587"))
    SMTP_USER = os.getenv("SMTP_USER", "").strip()
    SMTP_PASSWORD = os.getenv("SMTP_PASSWORD", "").strip()
    SMTP_FROM = os.getenv("SMTP_FROM", "noreply@manishedupathplatform.com").strip()

    # Optional Live AI Key
    OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "").strip()
    OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-4o-mini").strip()

    # Default Admin Credentials (can be changed from Admin Panel)
    DEFAULT_ADMIN_USERNAME = "admin"
    DEFAULT_ADMIN_PASSWORD = "Manishprasad705"
