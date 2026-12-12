import os
import sqlite3
from werkzeug.security import generate_password_hash
from config import Config

try:
    from flask import g, has_app_context
except ImportError:
    g = None
    def has_app_context():
        return False

def _create_connection():
    conn = sqlite3.connect(Config.DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn

def get_db():
    if has_app_context():
        if "db" not in g:
            g.db = _create_connection()
        return g.db
    return _create_connection()

def close_db(e=None):
    if has_app_context():
        db = g.pop("db", None)
        if db is not None:
            db.close()

def init_db():
    os.makedirs(Config.UPLOAD_FOLDER, exist_ok=True)
    os.makedirs(Config.EMAIL_OUTBOX_FOLDER, exist_ok=True)

    schema_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "schema.sql")
    conn = _create_connection()
    with open(schema_path, "r", encoding="utf-8") as f:
        conn.executescript(f.read())

    # Safe column migration if upgrading an older database file
    existing_cols = {r["name"] for r in conn.execute("PRAGMA table_info(transactions)").fetchall()}
    for col_name, col_def in [
        ("utr_number", "TEXT DEFAULT ''"),
        ("payer_upi", "TEXT DEFAULT ''"),
        ("payment_proof_url", "TEXT DEFAULT ''"),
        ("admin_note", "TEXT DEFAULT ''"),
        ("verified_by", "INTEGER DEFAULT NULL"),
    ]:
        if col_name not in existing_cols:
            conn.execute(f"ALTER TABLE transactions ADD COLUMN {col_name} {col_def}")

    # 1. Seed default system settings
    default_settings = {
        "auto_logout_on_minimize": "true",
        "monthly_plan_price": str(int(Config.MONTHLY_PLAN_PRICE)),
        "storage_warning_gb": str(Config.STORAGE_WARNING_GB),
        "storage_limit_gb": str(Config.STORAGE_HARD_LIMIT_GB),
        "simulated_extra_bytes": "0",
        "platform_name": Config.PLATFORM_NAME,
        "owner_name": Config.OWNER_NAME,
        "owner_title": Config.OWNER_TITLE,
        "owner_photo_url": Config.DEFAULT_OWNER_PHOTO,
        "copyright_years": Config.COPYRIGHT_YEARS,
        "payment_qr_url": Config.DEFAULT_PAYMENT_QR,
        "payment_upi_id": Config.PAYMENT_UPI_ID,
        "payment_upi_alt": Config.PAYMENT_UPI_ALT,
        "payment_upi_number": Config.PAYMENT_UPI_NUMBER,
        "payment_approval_mode": Config.PAYMENT_APPROVAL_MODE,
        "cloud_storage_provider": Config.CLOUD_STORAGE_PROVIDER,
        "cloud_storage_bucket": Config.CLOUD_STORAGE_BUCKET,
        "cloud_storage_region": Config.CLOUD_STORAGE_REGION,
        "cloud_storage_endpoint": Config.CLOUD_STORAGE_ENDPOINT,
        "cloud_storage_public_url": Config.CLOUD_STORAGE_PUBLIC_URL,
    }
    for k, v in default_settings.items():
        conn.execute(
            "INSERT OR IGNORE INTO system_settings (key, value) VALUES (?, ?)", (k, v)
        )

    # 2. Seed default Admin account (admin / Manishprasad705)
    admin_row = conn.execute("SELECT id FROM users WHERE role = 'admin' LIMIT 1").fetchone()
    if not admin_row:
        conn.execute(
            """
            INSERT INTO users (username, email, password_hash, full_name, role, qualification, subscription_plan)
            VALUES (?, ?, ?, ?, 'admin', 'Administrator', 'monthly_100')
            """,
            (
                Config.DEFAULT_ADMIN_USERNAME,
                "admin@manishedupath.local",
                generate_password_hash(Config.DEFAULT_ADMIN_PASSWORD, method="pbkdf2:sha256"),
                "Platform Administrator",
            ),
        )
        admin_id = conn.execute("SELECT last_insert_rowid()").fetchone()[0]
    else:
        admin_id = admin_row["id"]

    # 3. Seed Demo Student & Employer accounts for instant local testing
    if not conn.execute("SELECT id FROM users WHERE username = 'student1'").fetchone():
        conn.execute(
            """
            INSERT INTO users (username, email, password_hash, full_name, role, phone, qualification, skills, bio)
            VALUES (?, ?, ?, ?, 'student', ?, ?, ?, ?)
            """,
            (
                "student1",
                "student1@manishedupath.local",
                generate_password_hash("student123", method="pbkdf2:sha256"),
                "Aarav Sharma",
                "+91-9876543210",
                "10+2 (Science - PCM)",
                "Physics, Chemistry, Mathematics, Python, Excel",
                "Aspiring NEET/Engineering candidate looking for structured preparation and entry-level internships.",
            ),
        )

    employer_row = conn.execute("SELECT id FROM users WHERE username = 'employer1'").fetchone()
    if not employer_row:
        conn.execute(
            """
            INSERT INTO users (username, email, password_hash, full_name, role, phone, company_name, bio)
            VALUES (?, ?, ?, ?, 'employer', ?, ?, ?)
            """,
            (
                "employer1",
                "hr@techvista.local",
                generate_password_hash("employer123", method="pbkdf2:sha256"),
                "Priya Verma (HR Lead)",
                "+91-9123456780",
                "TechVista India Pvt. Ltd.",
                "Hiring freshers and skilled graduates across Healthcare Tech, EdTech, and Software.",
            ),
        )
        employer_id = conn.execute("SELECT last_insert_rowid()").fetchone()[0]
    else:
        employer_id = employer_row["id"]

    # 4. Seed 45 NEET / Entrance Questions (15 Physics, 15 Chemistry, 15 Math)
    q_count = conn.execute("SELECT COUNT(*) AS c FROM neet_questions").fetchone()["c"]
    if q_count == 0:
        questions = [
            # Physics (15)
            ("Physics", "What is the SI unit of electric flux?", "N·m²/C", "N/C", "J/C", "V/m", "A", "Electric flux Φ = E·A, so its SI unit is (N/C)·m² = N·m²/C."),
            ("Physics", "A body is projected vertically upward with velocity 20 m/s. Taking g = 10 m/s², what is the maximum height reached?", "10 m", "20 m", "40 m", "5 m", "B", "H = u²/(2g) = 400/20 = 20 m."),
            ("Physics", "Which of the following electromagnetic waves has the shortest wavelength?", "Infrared", "Ultraviolet", "X-rays", "Gamma rays", "D", "Gamma rays have the highest frequency and shortest wavelength in the EM spectrum."),
            ("Physics", "Two resistors of 6 Ω and 3 Ω are connected in parallel. Their equivalent resistance is:", "9 Ω", "4.5 Ω", "2 Ω", "1.5 Ω", "C", "1/R = 1/6 + 1/3 = 3/6 => R = 2 Ω."),
            ("Physics", "According to Newton's second law, the rate of change of linear momentum is directly proportional to:", "Velocity", "Applied external force", "Kinetic energy", "Mass", "B", "F = dp/dt."),
            ("Physics", "The escape velocity from the surface of the Earth is approximately:", "7.9 km/s", "9.8 km/s", "11.2 km/s", "15.0 km/s", "C", "Escape velocity v_e = sqrt(2gR) ≈ 11.2 km/s."),
            ("Physics", "In a simple harmonic motion, acceleration is maximum at:", "Mean position", "Extreme position", "Midway between mean and extreme", "Everywhere constant", "B", "a = -ω²x is maximum in magnitude at extreme displacement x = ±A."),
            ("Physics", "The power of a convex lens of focal length 25 cm is:", "+4 D", "-4 D", "+0.04 D", "+2.5 D", "A", "P = 1/f(m) = 1/0.25 = +4 Dioptres."),
            ("Physics", "Which semiconductor device is primarily used as a voltage regulator?", "LED", "Photodiode", "Zener diode", "Solar cell", "C", "A Zener diode operating in reverse breakdown maintains a constant voltage."),
            ("Physics", "Work done by a centripetal force on a body moving in a uniform circular path is:", "mv²/r", "Positive", "Negative", "Zero", "D", "Centripetal force is always perpendicular to instantaneous displacement, so W = F·s·cos90° = 0."),
            ("Physics", "The dimensional formula of Planck's constant (h) is identical to that of:", "Linear momentum", "Angular momentum", "Torque", "Impulse", "B", "Both h and angular momentum have dimensions [M L² T⁻¹]."),
            ("Physics", "In an isothermal process for an ideal gas, which quantity remains constant?", "Pressure", "Volume", "Internal energy", "Entropy", "C", "Temperature is constant in an isothermal process, so internal energy U(T) of an ideal gas stays constant."),
            ("Physics", "When light travels from air into glass, which property does NOT change?", "Wavelength", "Speed", "Frequency", "Direction", "C", "Frequency depends only on the source and remains unchanged across media."),
            ("Physics", "A transformer works on the principle of:", "Self-induction", "Mutual induction", "Eddy currents", "Photoelectric effect", "B", "Transformers transfer AC energy between coils via mutual electromagnetic induction."),
            ("Physics", "The kinetic energy of a body of mass 2 kg moving with speed 5 m/s is:", "10 J", "25 J", "50 J", "5 J", "B", "KE = 1/2 m v² = 0.5 × 2 × 25 = 25 J."),

            # Chemistry (15)
            ("Chemistry", "What is the pH of a 0.001 M aqueous solution of HCl at 25°C?", "1", "2", "3", "4", "C", "HCl is a strong acid: [H⁺] = 10⁻³ M, so pH = -log(10⁻³) = 3."),
            ("Chemistry", "Which orbital has the shape of a dumbbell?", "s-orbital", "p-orbital", "d-orbital", "f-orbital", "B", "p-orbitals have two lobes giving a dumbbell shape."),
            ("Chemistry", "The hybridization of the central carbon atom in methane (CH₄) is:", "sp", "sp²", "sp³", "dsp²", "C", "Carbon forms 4 sigma bonds in CH₄ with tetrahedral geometry (sp³)."),
            ("Chemistry", "Which element has the highest electronegativity on the Pauling scale?", "Oxygen", "Chlorine", "Nitrogen", "Fluorine", "D", "Fluorine has the highest electronegativity (~3.98)."),
            ("Chemistry", "Avogadro's number is equal to:", "6.022 × 10²³", "6.022 × 10²²", "3.011 × 10²³", "1.602 × 10⁻¹⁹", "A", "One mole contains 6.022 × 10²³ elementary entities."),
            ("Chemistry", "Which functional group is present in aldehydes?", "-OH", "-COOH", "-CHO", "-CO-", "C", "Aldehydes contain the terminal formyl group -CHO."),
            ("Chemistry", "According to Boyle's Law, at constant temperature, the volume of a fixed mass of gas is:", "Directly proportional to pressure", "Inversely proportional to pressure", "Independent of pressure", "Proportional to P²", "B", "P₁V₁ = P₂V₂ at constant T and n."),
            ("Chemistry", "The oxidation state of Mn in KMnO₄ is:", "+5", "+6", "+7", "+4", "C", "+1 + x + 4(-2) = 0 => x = +7."),
            ("Chemistry", "Which of the following is an example of a strong electrolyte?", "CH₃COOH", "NH₄OH", "NaCl", "Glucose", "C", "NaCl dissociates completely into Na⁺ and Cl⁻ ions in water."),
            ("Chemistry", "The IUPAC name of CH₃-CH₂-OH is:", "Methanol", "Ethanol", "Propanol", "Methoxymethane", "B", "Two carbons with a hydroxyl group form Ethanol."),
            ("Chemistry", "Which gas is evolved when zinc reacts with dilute sulfuric acid?", "Oxygen", "Sulfur dioxide", "Hydrogen", "Chlorine", "C", "Zn + H₂SO₄ -> ZnSO₄ + H₂↑."),
            ("Chemistry", "A catalyst increases the rate of a chemical reaction by:", "Increasing activation energy", "Lowering activation energy", "Changing ΔH of reaction", "Shifting equilibrium constant", "B", "A catalyst provides an alternative pathway with lower activation energy."),
            ("Chemistry", "Which of the following is an aromatic compound?", "Cyclohexane", "Benzene", "Ethene", "Butane", "B", "Benzene (C₆H₆) obeys Hückel's (4n+2) π-electron rule with 6 π-electrons."),
            ("Chemistry", "The molecular geometry of CO₂ is:", "Bent", "Trigonal planar", "Linear", "Tetrahedral", "C", "CO₂ has sp hybridization on carbon with zero lone pairs, giving a linear 180° shape."),
            ("Chemistry", "Which vitamin is also known as Ascorbic Acid?", "Vitamin A", "Vitamin B12", "Vitamin C", "Vitamin D", "C", "Ascorbic acid is Vitamin C."),

            # Math (15)
            ("Math", "What is the derivative of sin(x) with respect to x?", "-cos(x)", "cos(x)", "tan(x)", "-sin(x)", "B", "d/dx [sin(x)] = cos(x)."),
            ("Math", "If log₁₀(x) = 3, then the value of x is:", "30", "100", "1000", "300", "C", "log₁₀(x) = 3 implies x = 10³ = 1000."),
            ("Math", "The roots of the quadratic equation x² - 5x + 6 = 0 are:", "1 and 6", "2 and 3", "-2 and -3", "5 and 6", "B", "(x - 2)(x - 3) = 0 => x = 2, 3."),
            ("Math", "What is the value of ∫ 2x dx from x = 0 to x = 3?", "6", "9", "12", "18", "B", "[x²]₀³ = 3² - 0² = 9."),
            ("Math", "In a right-angled triangle, if sin(θ) = 3/5, then cos(θ) equals:", "4/5", "3/4", "5/4", "2/5", "A", "cos(θ) = sqrt(1 - (3/5)²) = sqrt(16/25) = 4/5."),
            ("Math", "What is the sum of the first 10 natural numbers (1 + 2 + ... + 10)?", "45", "50", "55", "60", "C", "n(n+1)/2 = 10 × 11 / 2 = 55."),
            ("Math", "If A = [[2, 1], [3, 4]], what is the determinant |A|?", "5", "8", "11", "3", "A", "|A| = (2×4) - (1×3) = 8 - 3 = 5."),
            ("Math", "How many ways can 4 distinct books be arranged on a shelf?", "12", "16", "24", "64", "C", "Number of permutations = 4! = 4 × 3 × 2 × 1 = 24."),
            ("Math", "What is the slope of the line 3x - y + 7 = 0?", "-3", "3", "1/3", "7", "B", "Rewriting as y = 3x + 7 shows slope m = 3."),
            ("Math", "The value of lim (x → 0) [sin(x) / x] is:", "0", "1", "∞", "-1", "B", "Standard trigonometric limit: lim_{x→0} sin(x)/x = 1."),
            ("Math", "If a fair die is rolled once, what is the probability of getting an even number?", "1/6", "1/3", "1/2", "2/3", "C", "Even outcomes are {2, 4, 6}, so P = 3/6 = 1/2."),
            ("Math", "The equation of a circle with center (0, 0) and radius 5 is:", "x² + y² = 5", "x² + y² = 10", "x² + y² = 25", "x + y = 25", "C", "Standard circle equation x² + y² = r² = 25."),
            ("Math", "What is the 6th term of the arithmetic progression 2, 5, 8, 11, ...?", "15", "17", "19", "20", "B", "a₆ = a + 5d = 2 + 5(3) = 17."),
            ("Math", "If f(x) = x³ + 2x, what is f'(2)?", "10", "12", "14", "8", "C", "f'(x) = 3x² + 2 => f'(2) = 3(4) + 2 = 14."),
            ("Math", "The value of (1 + i)² where i = √(-1) is:", "2", "-2", "2i", "-2i", "C", "(1 + i)² = 1 + 2i + i² = 1 + 2i - 1 = 2i."),
        ]
        conn.executemany(
            """
            INSERT INTO neet_questions (subject, question_text, option_a, option_b, option_c, option_d, correct_option, explanation)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            questions,
        )

    # 5. Seed Sample eBooks (with Telegram links managed by Admin)
    if conn.execute("SELECT COUNT(*) AS c FROM ebooks").fetchone()["c"] == 0:
        ebooks = [
            (
                "NEET Physics Formula Master Handbook",
                "Dr. R.K. Mishra",
                "Physics",
                "Complete chapter-wise Mechanics, Electrodynamics, Optics, and Modern Physics formulas & solved PYQs.",
                0.0,
                "https://t.me/edupath_resources/101",
                12.5,
                "#1d4ed8",
                admin_id,
            ),
            (
                "Organic Chemistry Reaction Mechanisms (Vol. 1)",
                "Prof. Sneha Iyer",
                "Chemistry",
                "Named reactions, stereochemistry cheat sheets, and high-yield NEET/JEE practice sets.",
                49.0,
                "https://t.me/edupath_resources/102",
                18.4,
                "#0f766e",
                admin_id,
            ),
            (
                "Mathematics Calculus & Algebra 500+ Solved Problems",
                "Prof. Vikramaditya Rao",
                "Math",
                "Step-by-step solutions covering Differentiation, Integration, Matrices, and Probability.",
                79.0,
                "https://t.me/edupath_resources/103",
                24.0,
                "#6d28d9",
                admin_id,
            ),
            (
                "10+2 Career Roadmap & Entrance Exam Compendium",
                "ManishEdupath_Platform Career Desk",
                "Career Guide",
                "Comprehensive guide to Medical, Engineering, Commerce, Law, and Design degrees after Class 12.",
                0.0,
                "https://t.me/edupath_resources/104",
                9.2,
                "#b45309",
                admin_id,
            ),
        ]
        conn.executemany(
            """
            INSERT INTO ebooks (title, author, category, description, price, telegram_link, file_size_mb, cover_color, uploaded_by)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            ebooks,
        )

    # 6. Seed Sample Naukri-style Jobs
    if conn.execute("SELECT COUNT(*) AS c FROM jobs").fetchone()["c"] == 0:
        jobs = [
            (
                employer_id,
                "Junior Python & Web Developer (Fresher)",
                "TechVista India Pvt. Ltd.",
                "Bengaluru / Remote",
                "0-2 Years",
                "₹4.5 - 7.0 LPA",
                "Full-time",
                "Python, Flask, HTML, CSS, SQL",
                "Join our EdTech engineering team to build scalable learning platforms, APIs, and student dashboards.",
            ),
            (
                employer_id,
                "Academic Subject Matter Expert (Physics / Chemistry)",
                "MedPrep Academy",
                "Delhi NCR / Hybrid",
                "0-3 Years",
                "₹3.6 - 6.0 LPA",
                "Full-time",
                "NEET Curriculum, Physics, Chemistry, Content Review",
                "Create high-accuracy mock tests, review student solutions, and mentor NEET aspirants online.",
            ),
            (
                employer_id,
                "Clinical Research Associate Trainee",
                "BioHeal Diagnostics",
                "Hyderabad",
                "0-1 Years",
                "₹3.2 - 5.0 LPA",
                "Full-time",
                "Life Sciences, B.Pharm/B.Sc, Documentation, Excel",
                "Assist clinical study coordinators with trial documentation, regulatory compliance, and data validation.",
            ),
            (
                employer_id,
                "Data Analyst Intern (10+2 / Undergraduate)",
                "FinMetric Analytics",
                "Mumbai / Remote",
                "Internship",
                "₹15,000 - 25,000 / month",
                "Internship",
                "Excel, Mathematics, SQL, Data Visualization",
                "Great opportunity for analytical students to work on business dashboards and market datasets.",
            ),
        ]
        conn.executemany(
            """
            INSERT INTO jobs (employer_id, title, company, location, experience, salary, job_type, skills_required, description)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            jobs,
        )

    # 7. Seed Default Trial Coupons (1 Day & 30 Days)
    if conn.execute("SELECT COUNT(*) AS c FROM coupons").fetchone()["c"] == 0:
        conn.executemany(
            """
            INSERT INTO coupons (code, duration_days, max_uses, created_by)
            VALUES (?, ?, ?, ?)
            """,
            [
                ("FREE1DAY", 1, 500, admin_id),
                ("WELCOME30", 30, 100, admin_id),
            ],
        )

    conn.commit()
    conn.close()
