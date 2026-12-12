import os
import smtplib
from datetime import datetime
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from config import Config

def send_answer_sheet_email(to_email: str, student_name: str, attempt_id: int, summary_html: str) -> dict:
    subject = f"NEET Exam Answer Sheet & Scorecard (Attempt #{attempt_id}) - ManishEdupath_Platform"
    os.makedirs(Config.EMAIL_OUTBOX_FOLDER, exist_ok=True)

    timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
    local_filename = f"answer_sheet_attempt_{attempt_id}_{timestamp}.html"
    local_path = os.path.join(Config.EMAIL_OUTBOX_FOLDER, local_filename)
    with open(local_path, "w", encoding="utf-8") as f:
        f.write(f"<!-- To: {to_email} | Subject: {subject} -->\n{summary_html}")

    if not Config.SMTP_HOST or not Config.SMTP_USER:
        return {
            "sent": True,
            "mode": "LOCAL_OUTBOX",
            "message": f"SMTP not configured; answer sheet email saved locally to sent_emails/{local_filename}",
            "local_file": local_filename,
        }

    try:
        msg = MIMEMultipart("alternative")
        msg["Subject"] = subject
        msg["From"] = Config.SMTP_FROM
        msg["To"] = to_email
        msg.attach(MIMEText(summary_html, "html"))

        with smtplib.SMTP(Config.SMTP_HOST, Config.SMTP_PORT, timeout=15) as server:
            server.starttls()
            server.login(Config.SMTP_USER, Config.SMTP_PASSWORD)
            server.sendmail(Config.SMTP_FROM, [to_email], msg.as_string())

        return {
            "sent": True,
            "mode": "SMTP",
            "message": f"Answer sheet emailed to {to_email}.",
            "local_file": local_filename,
        }
    except Exception as exc:
        return {
            "sent": False,
            "mode": "SMTP_ERROR",
            "message": f"SMTP error ({exc}); copy saved in sent_emails/{local_filename}.",
            "local_file": local_filename,
        }
