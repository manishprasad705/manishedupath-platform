# ManishEdupath_Platform — Multi-User NEET Exam, eBook Store, Career Portal & Productivity Platform

A modular, full-stack web platform ready for **local testing** and **cloud deployment** (Render, Railway, PythonAnywhere, VPS, or Docker).

---

## Included Modules

1. **Relational Database & Multi-User Authentication (`schema.sql`, `modules/auth_module.py`)**
   - 17 normalized relational tables with foreign keys & indexes (`users`, `sessions`, `neet_questions`, `neet_attempts`, `ebooks`, `transactions`, `downloads`, `resumes`, `jobs`, `job_applications`, `coupons`, `coupon_redemptions`, `diary_entries`, `alarms`, `activity_logs`, `storage_alerts`, `system_settings`).
   - Role-based access control for **Students**, **Employers**, and **Admins**.
   - **Window-Minimize Auto-Logout** security control across the platform (configurable by Admin, always strictly enforced during NEET exams).
2. **NEET Exam Interface (`modules/neet_module.py`)**
   - Distraction-free exam screen with **Physics, Chemistry, and Math** tabs and randomized question selection (45 starter questions preloaded + Admin bank manager).
   - Persistent **3-hour timer** that automatically submits at `00:00:00`.
   - Instant Answer Sheet with `+4 / -1` marking breakdown and explanations, plus automated Email delivery (via SMTP in production, or saved locally in `sent_emails/` when SMTP is not configured).
   - Strict anti-cheat: minimizing the window, switching tabs, right-clicking, or trying to copy questions (`Ctrl+C`) immediately logs out the user.
3. **eBook Library, Telegram Link Manager & PhonePe Gateway (`modules/ebooks_module.py`)**
   - Admin pastes direct Telegram file links (`https://t.me/...`) and attaches price, description, category, and file size.
   - Built-in **PhonePe Payment Gateway** integration (works out-of-the-box in **Local Sandbox Mode**; add `PHONEPE_MERCHANT_ID` and `PHONEPE_SALT_KEY` in `.env` for live checkout).
   - Tracks every download for Admin analytics.
4. **Resume Builder, Naukri-Style Job Board & AI Career Counselor (`modules/career_module.py`)**
   - **Resume Builder**: Live preview + Print/Save PDF with 2 Free templates and 3 Premium templates (locked behind active subscription or trial code).
   - **Job Board**: Card-style Naukri.com layout where Employers post vacancies, review applicants, and update hiring statuses, while Students apply in 1 click and track applications.
   - **AI Career Counselor**: Analyzes qualifications (10th, 10+2 Science PCB/PCM, Commerce, Arts, Graduate) to recommend courses, entrance exams, and prerequisites.
5. **Productivity Suite (`modules/productivity_module.py`)**
   - **Private Diary** with reminder date/time popups.
   - **Functional Alarm System** with Web Audio ringtone, Snooze, and Dismiss.
   - **Scientific Calculator** (DEG/RAD, trig, logs, powers, factorials).
   - **Embedded AI Chatbot** (built-in offline tutor locally + optional `OPENAI_API_KEY` hook for live AI).
6. **Admin Tracking Dashboard, Trial Coupons & Storage Monitor (`modules/admin_module.py`)**
   - Default Admin login: **`admin`** / **`Manishprasad705`** (updatable anytime inside Admin → *Admin Credentials & Settings*).
   - **Trial / Coupon Generator**: Create custom codes (1 day, 7 days, 1 month, etc.) that auto-expire and steer users toward the **₹100/month** subscription plan (`FREE1DAY` and `WELCOME30` pre-seeded).
   - **Storage Monitoring System**: Tracks DB + uploads + resources, triggers an **Admin Alert at 8 GB**, and enforces a **Hard Limit at 10 GB** (HTTP 507 block) to prevent overage costs. Includes a built-in test simulator.
   - **Modular Architecture**: Add new future modules by dropping a Blueprint file in `modules/` and registering it in `modules/__init__.py`.

---

## Step 1: Run Locally (Check on Your Computer)

### Windows (1-Click)
1. Extract `ManishEdupath_Platform-v6.zip`.
2. Double-click **`run_local.bat`**.
3. Open your browser at **`http://127.0.0.1:5000`**.

### Mac / Linux (or Manual Terminal)
```bash
cd ManishEdupath_Platform
python3 -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env            # Windows: copy .env.example .env
python app.py
```
Then open **`http://127.0.0.1:5000`**.

### Pre-Seeded Test Accounts
| Role | Username | Password |
| :--- | :--- | :--- |
| **Admin** | `admin` | `Manishprasad705` |
| **Student** | `student1` | `student123` |
| **Employer** | `employer1` | `employer123` |

Pre-seeded Trial Coupons: **`FREE1DAY`** (1 day) and **`WELCOME30`** (30 days).

---

## Step 2: Deploy to a Live Website

### Option A: Render.com / Railway (Fastest)
1. Push the extracted `ManishEdupath_Platform` folder to a GitHub repository.
2. Create a new **Web Service** on Render or Railway connected to your repo.
3. **Build Command**: `pip install -r requirements.txt`
4. **Start Command**: `gunicorn app:app --bind 0.0.0.0:$PORT --workers 2 --threads 4`
5. Add Environment Variables from `.env.example` (set `SECRET_KEY`, `APP_BASE_URL`, `PHONEPE_MERCHANT_ID`, `PHONEPE_SALT_KEY`, `SMTP_*`, and optionally `OPENAI_API_KEY`).
6. Attach a Persistent Disk mounted to store `manishedupath.db` (or set `DB_PATH` on your persistent mount).

### Option B: Docker / VPS (Ubuntu / DigitalOcean / Hostinger VPS)
```bash
docker build -t manishedupath-platform .
docker run -d -p 80:5000 --env-file .env --name edupath manishedupath-platform
```

---

## Website Branding, Embedded Owner Photo & Global Legal Footer (v3)

- **Website Name**: `ManishEdupath_Platform` (customizable in Admin → *Admin Credentials & Settings*).
- **Owner Photo (Downside Footer)**: Shown on both the Login screen and Main Dashboard footer.
  - Your real owner photo is already embedded by default (`static/img/owner-photo.jpg`). To replace it anytime: Log in as Admin (`admin` / `Manishprasad705`) → **Admin Credentials & Settings** → **Upload & Show Owner Photo in Footer** (JPG/PNG/WEBP). It updates immediately across the entire website!
- **Global Rights & World Policy Notice**: Displays `© 2026-2031 ManishEdupath_Platform • All Rights Reserved` along with downside small print covering international copyright protection (Berne Convention & WIPO Copyright Treaty), strict prohibition on unauthorized copying/reproduction, and clickable modals for **Global Terms & Conditions**, **Copyright & Anti-Piracy Policy**, **Privacy Policy (GDPR / DPDP / CCPA)**, and **Subscription & Refund Policy**.

---

## Local HTTP Browsing & Check Details (v4)

- **Auto-Launch Local Browser**: Running `run_local.bat` or `python app.py` starts the HTTP server on `http://127.0.0.1:5000` (automatically picks the next free port if 5000 is busy) and opens your default browser automatically.
- **Same Wi-Fi / Mobile Testing**: The startup console and `/local-check` page automatically display your PC's LAN HTTP URL (e.g., `http://192.168.x.x:5000`) so you can also open and test the site on your phone over Wi-Fi.
- **Visual Check Details Page (`/local-check`)**:
  - Click **🌐 Local Check** in the top bar (or open `http://127.0.0.1:5000/local-check`).
  - Displays all local & LAN HTTP links with 1-click Copy/Browse buttons, runs **live HTTP 200 OK endpoint probes with latency (ms)**, verifies all 17 SQLite tables, checks your embedded Owner Photo & 2026-2031 footer policy, and shows a **Pre-Deployment Readiness Checklist**.
- **Command-Line Check Tool (`check_local.bat` / `python check_local.py`)**: Double-click `check_local.bat` while the server is running to print a PASS/FAIL verification report in Command Prompt.

---

## PhonePe / UPI QR Scanner Payment System (v5)

- **Embedded QR Scanner**: Your cleanly cropped PhonePe UPI QR code (`static/img/payment-qr.png`) automatically pops up whenever a user purchases the **₹100/month All-Access Plan**, any **Paid eBook**, or clicks a **Premium Resume Template**.
- **UPI Details & Mobile Tap-to-Pay**: Displays 1-click Copy buttons for `9060196522-2@ibl`, `9060196522-2@ybl`, and `9060196522`, plus a direct `upi://pay` button for mobile browsers.
- **After-Payment Service Unlock**:
  1. User scans the QR code, pays the exact amount, enters their **12-digit UPI UTR number** (and optional payment screenshot), and clicks **Confirm Payment & Get Service**.
  2. **Safe Admin Approval Mode (Default)**: Payment appears in **Admin Dashboard → 💳 UPI Payments** where you verify the UTR in your PhonePe/ICICI app and click **✅ Approve & Unlock** in 1 click to activate the user's service immediately.
  3. **Instant Auto-Unlock Mode (Optional)**: Inside **Admin Dashboard → Admin Credentials & Settings**, you can switch to **Instant Auto-Unlock on 12-Digit UTR** if you want services to unlock automatically upon valid UTR entry.

---

## Deploying on Render + 10 GB Free Cloud Storage (Cloudflare R2 / Backblaze B2) (v6)

1. **Create 10 GB Free Bucket**:
   - **Cloudflare R2** (`10 GB-month` free storage, `$0` egress): Create a bucket in R2, create an R2 API Token (Read & Write), and note your Account ID + Endpoint (`https://<account_id>.r2.cloudflarestorage.com`) and optional public `.r2.dev` URL.
   - **Backblaze B2** (`10 GB` free storage): Create a B2 bucket, create an Application Key, and note your S3 endpoint (e.g. `https://s3.us-west-004.backblazeb2.com`) and region.
2. **Deploy Web App on Render**:
   - Push the extracted `ManishEdupath_Platform` folder to GitHub (includes `render.yaml`, `Procfile`, and `requirements.txt`).
   - On Render, select **New → Web Service** (or Blueprint) connected to your GitHub repo.
   - Add `CLOUD_STORAGE_PROVIDER` (`r2` or `b2`), `CLOUD_STORAGE_BUCKET`, `CLOUD_STORAGE_REGION`, `CLOUD_STORAGE_ENDPOINT` (or `CLOUDFLARE_ACCOUNT_ID`), `CLOUD_STORAGE_ACCESS_KEY`, `CLOUD_STORAGE_SECRET_KEY`, and `APP_BASE_URL` in Render **Environment** variables.
3. **Verify Connection**:
   - Log in as Admin (`admin` / `Manishprasad705`) → **Admin Credentials & Settings** → click **⚡ Test R2 / B2 Connection** and visit `/local-check`.
